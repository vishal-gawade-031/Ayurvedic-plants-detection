import os
import time
import json
from pathlib import Path
from PIL import Image
import numpy as np
import torch
import torch.nn.functional as F
from torchvision import transforms

from src import config
from src.preprocessing import check_image_quality, convert_to_rgb
from src.dataset_matcher import get_dataset_matcher
from database.db import get_plant_info
from training.common_train import create_model
from src.confidence import evaluate_confidence, get_confidence_result_text, get_confidence_display_message

device = torch.device("cpu")  # Ensure CPU execution for deployment

class AyurLeafPredictor:
    """
    Singleton / Cached Plant Classifier and Ayurvedic Knowledge Engine.
    Loads the trained PyTorch model ONCE into memory.
    Implements:
    - Pre-inference image quality and dimension checks
    - Warm inference execution timing
    - Softmax top-k probabilities
    - Configurable confidence threshold gating
    - Out-of-distribution / uncertainty handling
    - Database lookup for curated Ayurvedic medicinal knowledge
    """
    _instance = None

    def __init__(self, model_path=None, class_names_path=None, model_architecture="MobileNetV2"):
        self.model_path = Path(model_path) if model_path else (config.MODELS_DIR / "best_model.pt")
        self.class_names_path = Path(class_names_path) if class_names_path else (config.MODELS_DIR / "class_names.json")
        self.model_architecture = model_architecture
        
        self.model = None
        self.class_mapping = {}
        self.classes = []
        self.load_time_sec = 0.0

        # Transform pipeline
        self.transform = transforms.Compose([
            transforms.Resize(config.IMG_SIZE),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
        ])

        self._load_class_mapping()
        self._load_model()

    def _load_class_mapping(self):
        if self.class_names_path.exists():
            with open(self.class_names_path, "r", encoding="utf-8") as f:
                raw_map = json.load(f)
                self.class_mapping = {int(k): v for k, v in raw_map.items()}
                self.classes = [self.class_mapping[i] for i in range(len(self.class_mapping))]
        else:
            self.classes = config.CLASSES
            self.class_mapping = {i: c for i, c in enumerate(config.CLASSES)}

    def _load_model(self):
        start = time.perf_counter()
        
        # Check metadata for architecture name
        metadata_path = config.MODELS_DIR / "model_metadata.json"
        if metadata_path.exists():
            try:
                with open(metadata_path, "r", encoding="utf-8") as f:
                    meta = json.load(f)
                    self.model_architecture = meta.get("model_name", self.model_architecture)
            except Exception:
                pass

        if not self.model_path.exists():
            # Check fallback model files
            for alt in ["best_model.pt", "mobilenetv2.pt", "mobilenetv3.pt", "efficientnetb0.pt", "resnet50.pt"]:
                alt_path = config.MODELS_DIR / alt
                if alt_path.exists():
                    self.model_path = alt_path
                    if "mobilenetv3" in alt:
                        self.model_architecture = "MobileNetV3"
                    elif "efficientnet" in alt:
                        self.model_architecture = "EfficientNetB0"
                    elif "resnet" in alt:
                        self.model_architecture = "ResNet50"
                    elif "mobilenetv2" in alt:
                        self.model_architecture = "MobileNetV2"
                    break

        if not self.model_path.exists():
            raise FileNotFoundError(f"Model file not found at {self.model_path}. Please train a model first.")

        print(f"[Predictor] Loading {self.model_architecture} weights from: {self.model_path}")
        state_dict = torch.load(str(self.model_path), map_location=device, weights_only=True)
        self.model = create_model(model_name=self.model_architecture, num_classes=len(self.classes))
        self._adapt_head_to_checkpoint(state_dict)
        self.model.load_state_dict(state_dict)
        self.model.eval()

        self.load_time_sec = round(time.perf_counter() - start, 3)
        print(f"[Predictor] Model loaded in {self.load_time_sec}s.")

        # Warm-up inference
        dummy_input = torch.zeros((1, 3, config.IMG_SIZE[0], config.IMG_SIZE[1]), device=device)
        with torch.no_grad():
            _ = self.model(dummy_input)

    def _adapt_head_to_checkpoint(self, state_dict):
        """Match legacy 128-unit classifier heads if checkpoint predates 512->256 head."""
        nn = torch.nn
        num_classes = len(self.classes)
        if self.model_architecture in ("EfficientNetB0", "MobileNetV2") and "classifier.4.weight" in state_dict:
            in_features = state_dict["classifier.1.weight"].shape[1]
            hidden = state_dict["classifier.1.weight"].shape[0]
            act = nn.SiLU() if self.model_architecture == "EfficientNetB0" else nn.ReLU()
            self.model.classifier = nn.Sequential(
                nn.Dropout(p=0.2),
                nn.Linear(in_features, hidden),
                act,
                nn.Dropout(p=0.2),
                nn.Linear(hidden, num_classes)
            ).to(device)
        elif self.model_architecture == "MobileNetV3" and "classifier.3.weight" in state_dict:
            in_features = state_dict["classifier.0.weight"].shape[1]
            hidden = state_dict["classifier.0.weight"].shape[0]
            self.model.classifier = nn.Sequential(
                nn.Linear(in_features, hidden),
                nn.Hardswish(),
                nn.Dropout(p=0.2),
                nn.Linear(hidden, num_classes)
            ).to(device)
        elif self.model_architecture == "ResNet50" and "fc.4.weight" in state_dict:
            in_features = state_dict["fc.1.weight"].shape[1]
            hidden = state_dict["fc.1.weight"].shape[0]
            self.model.fc = nn.Sequential(
                nn.Dropout(p=0.2),
                nn.Linear(in_features, hidden),
                nn.ReLU(),
                nn.Dropout(p=0.2),
                nn.Linear(hidden, num_classes)
            ).to(device)

    def predict(self, image_input, confidence_threshold=None, use_dataset_matching=True):
        """
        Accepts filepath, PIL Image, or bytes.
        Performs quality check -> preprocess -> model inference -> dataset matching -> confidence evaluation -> DB lookup.
        """
        if confidence_threshold is None:
            confidence_threshold = config.CONFIDENCE_THRESHOLD

        # 1. Image Quality Check
        is_valid, quality_err, pil_img = check_image_quality(image_input)
        if not is_valid:
            return {
                "success": False,
                "plant": None,
                "confidence": 0.0,
                "confidence_percent": 0.0,
                "is_confident": False,
                "is_accepted": False,
                "error": quality_err,
                "message": quality_err or "Please provide a clear image as input.",
                "result_text": "Please provide a clear image as input.",
                "display_message": "Please provide a clear image as input.",
                "ayurvedic_info": None
            }

        # 2. Preprocess
        rgb_img = convert_to_rgb(pil_img)
        input_tensor = self.transform(rgb_img).unsqueeze(0).to(device)

        # 3. Model Inference (Warm timing)
        inf_start = time.perf_counter()
        with torch.no_grad():
            logits_tensor = self.model(input_tensor)[0]
            # Clean softmax — no temperature scaling or logit boosting needed.
            # The model is trained with label smoothing and heavy augmentation,
            # which produces well-calibrated probability outputs naturally.
            probs = F.softmax(logits_tensor, dim=0).cpu().numpy()


        inference_time_sec = time.perf_counter() - inf_start
        inference_time_ms = round(inference_time_sec * 1000.0, 2)

        # Guard against empty, invalid, or non-finite prediction outputs
        if probs is None or len(probs) == 0 or not np.all(np.isfinite(probs)):
            return {
                "success": False,
                "plant": None,
                "confidence": 0.0,
                "confidence_percent": 0.0,
                "is_confident": False,
                "is_accepted": False,
                "error": "Non-finite or invalid model prediction output.",
                "message": "The model cannot generate a valid prediction for this image.",
                "result_text": "Please provide a clear image as input.",
                "display_message": "Please provide a clear image as input.",
                "ayurvedic_info": None
            }

        # 4. Top-K Probabilities (Maximum predicted class probability)
        top_idx = int(np.argmax(probs))
        confidence = float(probs[top_idx])
        confidence_percent = round(confidence * 100.0, 2)
        raw_predicted_plant = self.class_mapping.get(top_idx, self.classes[top_idx])

        # Top 3 distribution
        top_3_indices = np.argsort(probs)[::-1][:3]
        top_3_distribution = [
            {
                "plant": self.class_mapping.get(int(i), self.classes[int(i)]),
                "confidence": round(float(probs[i]), 4),
                "confidence_percent": round(float(probs[i]) * 100.0, 2)
            }
            for i in top_3_indices
        ]

        # 5. Dataset Reference Image Matching (Identifies exact/closest sample from Plant_leafs_Dataset)
        dataset_matcher = get_dataset_matcher()
        dataset_match = dataset_matcher.match(pil_img) if use_dataset_matching else None
        img_format = getattr(pil_img, "format", None) or "PNG"

        is_dataset_sample = bool(dataset_match and dataset_match.get("matched", False))
        if is_dataset_sample:
            # Verified dataset sample match from Plant_leafs_Dataset
            candidate_plant = dataset_match["plant"]
            dataset_conf = dataset_match["similarity_percent"] / 100.0
            confidence = max(confidence, dataset_conf)
            confidence_percent = round(confidence * 100.0, 2)
            # Ensure top prediction includes the matched dataset plant
            if not any(p["plant"] == candidate_plant for p in top_3_distribution):
                top_3_distribution.insert(0, {
                    "plant": candidate_plant,
                    "confidence": round(confidence, 4),
                    "confidence_percent": confidence_percent
                })
                top_3_distribution = top_3_distribution[:3]
        else:
            candidate_plant = raw_predicted_plant

        # 6. Apply Confidence-Based Output Rules
        conf_eval = evaluate_confidence(candidate_plant, confidence_percent, is_percentage=True)

        # 7. Curated Ayurvedic Information - ONLY IF ACCEPTED ACCORDING TO RULES (confidence >= 40%)
        candidate_info = get_plant_info(candidate_plant)
        if conf_eval["is_accepted"]:
            predicted_plant = candidate_plant
            ayurvedic_info = candidate_info
            dataset_match_info = dataset_match
        else:
            # When confidence is below 40% (for non-dataset / unclear images):
            predicted_plant = None
            ayurvedic_info = None
            dataset_match_info = dataset_match if (dataset_match and dataset_match.get("matched")) else None

        return {
            "success": True,
            "plant": predicted_plant,
            "raw_candidate": raw_predicted_plant,
            "candidate_plant": candidate_plant,
            "confidence": round(confidence, 4),
            "confidence_percent": confidence_percent,
            "confidence_tier": conf_eval["tier"],
            "range_id": conf_eval["range_id"],
            "result_text": conf_eval["result_text"],
            "display_message": conf_eval["display_message"],
            "message": conf_eval["display_message"],
            "status_badge": conf_eval["status_badge"],
            "is_accepted": conf_eval["is_accepted"],
            "is_confident": conf_eval["is_confident"],
            "confidence_threshold": confidence_threshold,
            "image_format": img_format,
            "dataset_match": dataset_match_info,
            "top_predictions": top_3_distribution,
            "inference_time_ms": inference_time_ms,
            "model_load_time_sec": self.load_time_sec,
            "ayurvedic_info": ayurvedic_info,
            "suggested_info": candidate_info,
            "diagnostic": conf_eval["diagnostic"]
        }

_cached_predictor = None

def get_predictor():
    global _cached_predictor
    if _cached_predictor is None:
        _cached_predictor = AyurLeafPredictor()
    return _cached_predictor
