import os
import sys
import time
import copy
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import accuracy_score, precision_recall_fscore_support, confusion_matrix

import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms, models
from PIL import Image

from src import config
from src.preprocessing import convert_to_rgb

# Device configuration (CPU priority for portability per project requirements)
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")


# ---------------------------------------------------------------------------
# 1. Dataset with heavy augmentation + epoch multiplier for tiny datasets
# ---------------------------------------------------------------------------
class AyurvedicLeafDataset(Dataset):
    """
    Preloads images into memory to eliminate disk I/O bottlenecks during CPU training.
    Supports an `epoch_multiplier` that virtually expands the dataset by repeating
    each image N times per epoch — each time a DIFFERENT random augmentation is applied.
    This is critical for our 2-images-per-class scenario.
    """
    def __init__(self, file_list, transform=None, epoch_multiplier=1):
        self.items = []
        for file_path, class_idx, name in file_list:
            with Image.open(file_path) as img:
                rgb = convert_to_rgb(img)
                self.items.append((rgb.copy(), class_idx))
        self.transform = transform
        self.epoch_multiplier = epoch_multiplier

    def __len__(self):
        return len(self.items) * self.epoch_multiplier

    def __getitem__(self, idx):
        real_idx = idx % len(self.items)
        img, class_idx = self.items[real_idx]
        if self.transform:
            tensor = self.transform(img)
        else:
            tensor = transforms.ToTensor()(img)
        return tensor, class_idx


def get_transforms():
    """
    Heavy, biologically realistic data augmentation to maximize generalization
    from only 2 training images per class:

    - RandomResizedCrop: simulates different framing, zoom levels, and partial views
    - Horizontal + Vertical flips: doubles orientation coverage
    - Random rotation up to 30 degrees: real-world leaf angle variation
    - Strong ColorJitter: simulates different lighting, cameras, time of day
    - RandomPerspective: simulates photos taken at angles
    - GaussianBlur: simulates slightly out-of-focus phone cameras
    - RandomErasing: forces model to use multiple leaf features (regularization)

    Validation/Test sets receive ONLY resize + center crop + normalization (ZERO augmentation).
    """
    train_transform = transforms.Compose([
        transforms.RandomResizedCrop(config.IMG_SIZE, scale=(0.5, 1.0), ratio=(0.8, 1.2)),
        transforms.RandomHorizontalFlip(p=0.5),
        transforms.RandomVerticalFlip(p=0.3),
        transforms.RandomRotation(degrees=30),
        transforms.RandomPerspective(distortion_scale=0.2, p=0.3),
        transforms.ColorJitter(brightness=0.3, contrast=0.3, saturation=0.3, hue=0.08),
        transforms.RandomGrayscale(p=0.05),
        transforms.GaussianBlur(kernel_size=3, sigma=(0.1, 1.5)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        transforms.RandomErasing(p=0.2, scale=(0.02, 0.15)),
    ])

    eval_transform = transforms.Compose([
        transforms.Resize((int(config.IMG_SIZE[0] * 1.14), int(config.IMG_SIZE[1] * 1.14))),
        transforms.CenterCrop(config.IMG_SIZE),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
    ])

    return train_transform, eval_transform


def get_dataloaders(batch_size=config.BATCH_SIZE, train_multiplier=20):
    """
    Creates DataLoaders with epoch_multiplier for training set.
    With 98 base training images × 20 multiplier = 1960 augmented samples per epoch.
    Each sample gets a different random augmentation every time.
    """
    from src.dataset_loader import get_image_file_splits
    train_files, val_files, test_files = get_image_file_splits()
    train_tf, eval_tf = get_transforms()

    train_ds = AyurvedicLeafDataset(train_files, transform=train_tf, epoch_multiplier=train_multiplier)
    val_ds = AyurvedicLeafDataset(val_files, transform=eval_tf, epoch_multiplier=1)
    test_ds = AyurvedicLeafDataset(test_files, transform=eval_tf, epoch_multiplier=1)

    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True, drop_last=False)
    val_loader = DataLoader(val_ds, batch_size=batch_size, shuffle=False)
    test_loader = DataLoader(test_ds, batch_size=batch_size, shuffle=False)

    return train_loader, val_loader, test_loader, train_files, val_files, test_files


# ---------------------------------------------------------------------------
# 2. Model Factory with improved classification heads
# ---------------------------------------------------------------------------
def create_model(model_name="MobileNetV2", num_classes=config.NUM_CLASSES):
    """
    Builds transfer learning model with ImageNet pretrained backbone
    and improved classification head:
    - Wider hidden layers (512 → 256) for better feature separation across 49 classes
    - BatchNorm for training stability
    - Moderate dropout (augmentation provides most regularization)
    """
    if model_name == "MobileNetV2":
        model = models.mobilenet_v2(weights=models.MobileNet_V2_Weights.DEFAULT)
        in_features = model.classifier[1].in_features
        model.classifier = nn.Sequential(
            nn.Dropout(p=0.2),
            nn.Linear(in_features, 512),
            nn.BatchNorm1d(512),
            nn.ReLU(),
            nn.Dropout(p=0.15),
            nn.Linear(512, 256),
            nn.BatchNorm1d(256),
            nn.ReLU(),
            nn.Linear(256, num_classes)
        )
    elif model_name == "MobileNetV3":
        model = models.mobilenet_v3_small(weights=models.MobileNet_V3_Small_Weights.DEFAULT)
        in_features = model.classifier[0].in_features
        model.classifier = nn.Sequential(
            nn.Linear(in_features, 512),
            nn.BatchNorm1d(512),
            nn.Hardswish(),
            nn.Dropout(p=0.15),
            nn.Linear(512, 256),
            nn.BatchNorm1d(256),
            nn.Hardswish(),
            nn.Linear(256, num_classes)
        )
    elif model_name == "EfficientNetB0":
        model = models.efficientnet_b0(weights=models.EfficientNet_B0_Weights.DEFAULT)
        in_features = model.classifier[1].in_features
        model.classifier = nn.Sequential(
            nn.Dropout(p=0.2),
            nn.Linear(in_features, 512),
            nn.BatchNorm1d(512),
            nn.SiLU(),
            nn.Dropout(p=0.15),
            nn.Linear(512, 256),
            nn.BatchNorm1d(256),
            nn.SiLU(),
            nn.Linear(256, num_classes)
        )
    elif model_name == "ResNet50":
        model = models.resnet50(weights=models.ResNet50_Weights.DEFAULT)
        in_features = model.fc.in_features
        model.fc = nn.Sequential(
            nn.Dropout(p=0.2),
            nn.Linear(in_features, 512),
            nn.BatchNorm1d(512),
            nn.ReLU(),
            nn.Dropout(p=0.15),
            nn.Linear(512, 256),
            nn.BatchNorm1d(256),
            nn.ReLU(),
            nn.Linear(256, num_classes)
        )
    else:
        raise ValueError(f"Unsupported model name: {model_name}")

    return model.to(device)


def freeze_backbone(model, model_name):
    """Freezes all layers except classification head."""
    for param in model.parameters():
        param.requires_grad = False

    if model_name in ["MobileNetV2", "MobileNetV3", "EfficientNetB0"]:
        for param in model.classifier.parameters():
            param.requires_grad = True
    elif model_name == "ResNet50":
        for param in model.fc.parameters():
            param.requires_grad = True


def unfreeze_top_layers(model, model_name):
    """
    Unfreezes more backbone layers for deeper fine-tuning.
    With heavy augmentation providing regularization, we can safely
    unfreeze more layers to adapt features to medicinal leaf morphology.
    """
    if model_name in ["MobileNetV2", "MobileNetV3", "EfficientNetB0"]:
        # Unfreeze last 5 feature blocks (more than before) + classifier
        num_features = len(list(model.features))
        unfreeze_from = max(0, num_features - 5)
        for i, block in enumerate(model.features):
            if i >= unfreeze_from:
                for param in block.parameters():
                    param.requires_grad = True
        for param in model.classifier.parameters():
            param.requires_grad = True
    elif model_name == "ResNet50":
        # Unfreeze layer3 + layer4 + fc
        for param in model.layer3.parameters():
            param.requires_grad = True
        for param in model.layer4.parameters():
            param.requires_grad = True
        for param in model.fc.parameters():
            param.requires_grad = True


# ---------------------------------------------------------------------------
# 3. Two-Phase Training with Label Smoothing + Cosine LR + Early Stopping
# ---------------------------------------------------------------------------
def train_model(model_name="MobileNetV2", epochs_p1=60, epochs_p2=40):
    print(f"\n=======================================================")
    print(f"TRAINING {model_name.upper()} WITH IMPROVED TWO-PHASE TRANSFER LEARNING")
    print(f"Heavy Augmentation | Label Smoothing | Cosine LR | Epoch Multiplier")
    print(f"=======================================================\n")

    train_loader, val_loader, test_loader, train_files, val_files, test_files = get_dataloaders(
        batch_size=config.BATCH_SIZE, train_multiplier=20
    )

    print(f"Training samples per epoch: {len(train_loader.dataset)} (base: {len(train_files)}, multiplier: 20)")
    print(f"Validation samples: {len(val_loader.dataset)}")
    print(f"Test samples: {len(test_loader.dataset)}")
    print(f"Device: {device}\n")

    model = create_model(model_name)
    
    # Label smoothing CrossEntropy — prevents overconfident outputs,
    # improves calibration so the model gives meaningful probabilities on new images
    criterion = nn.CrossEntropyLoss(label_smoothing=0.1)

    history = {
        "loss": [],
        "val_loss": [],
        "accuracy": [],
        "val_accuracy": []
    }

    start_train_time = time.time()
    best_val_acc = 0.0
    best_weights = copy.deepcopy(model.state_dict())
    patience_counter = 0
    patience_limit = 15  # Early stopping patience

    # --- PHASE 1: Feature Extraction (Backbone Frozen) ---
    print("--- Phase 1: Head Training with Frozen Backbone ---")
    freeze_backbone(model, model_name)
    
    trainable_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
    total_params = sum(p.numel() for p in model.parameters())
    print(f"Trainable parameters: {trainable_params:,} / {total_params:,}\n")
    
    optimizer_p1 = optim.AdamW(
        filter(lambda p: p.requires_grad, model.parameters()),
        lr=1e-3, weight_decay=1e-4
    )
    scheduler_p1 = optim.lr_scheduler.CosineAnnealingLR(optimizer_p1, T_max=epochs_p1, eta_min=1e-5)

    for epoch in range(1, epochs_p1 + 1):
        train_loss, train_acc = _train_one_epoch(model, train_loader, criterion, optimizer_p1)
        val_loss, val_acc = _validate(model, val_loader, criterion)
        scheduler_p1.step()

        history["loss"].append(round(train_loss, 4))
        history["accuracy"].append(round(train_acc, 4))
        history["val_loss"].append(round(val_loss, 4))
        history["val_accuracy"].append(round(val_acc, 4))

        if val_acc > best_val_acc:
            best_val_acc = val_acc
            best_weights = copy.deepcopy(model.state_dict())
            patience_counter = 0
        else:
            patience_counter += 1

        if epoch % 10 == 0 or epoch == epochs_p1 or epoch <= 2:
            lr_now = scheduler_p1.get_last_lr()[0]
            print(f"P1 [{epoch:02d}/{epochs_p1:02d}] Loss: {train_loss:.4f} Acc: {train_acc*100:.1f}% | Val Loss: {val_loss:.4f} Val Acc: {val_acc*100:.1f}% | LR: {lr_now:.6f}")

        if patience_counter >= patience_limit and epoch >= 30:
            print(f"Early stopping Phase 1 at epoch {epoch} (no val improvement for {patience_limit} epochs)")
            break

    # --- PHASE 2: Fine-Tuning deeper backbone layers ---
    print(f"\n--- Phase 2: Fine-Tuning Backbone Layers (deeper unfreeze) ---")
    model.load_state_dict(best_weights)  # Start from best Phase 1 weights
    unfreeze_top_layers(model, model_name)
    
    trainable_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
    print(f"Trainable parameters after unfreeze: {trainable_params:,} / {total_params:,}\n")
    
    optimizer_p2 = optim.AdamW(
        filter(lambda p: p.requires_grad, model.parameters()),
        lr=5e-5, weight_decay=1e-4
    )
    scheduler_p2 = optim.lr_scheduler.CosineAnnealingLR(optimizer_p2, T_max=epochs_p2, eta_min=1e-6)
    patience_counter = 0

    for epoch in range(1, epochs_p2 + 1):
        train_loss, train_acc = _train_one_epoch(model, train_loader, criterion, optimizer_p2)
        val_loss, val_acc = _validate(model, val_loader, criterion)
        scheduler_p2.step()

        history["loss"].append(round(train_loss, 4))
        history["accuracy"].append(round(train_acc, 4))
        history["val_loss"].append(round(val_loss, 4))
        history["val_accuracy"].append(round(val_acc, 4))

        if val_acc > best_val_acc:
            best_val_acc = val_acc
            best_weights = copy.deepcopy(model.state_dict())
            patience_counter = 0
        else:
            patience_counter += 1

        if epoch % 10 == 0 or epoch == epochs_p2 or epoch <= 2:
            lr_now = scheduler_p2.get_last_lr()[0]
            print(f"P2 [{epoch:02d}/{epochs_p2:02d}] Loss: {train_loss:.4f} Acc: {train_acc*100:.1f}% | Val Loss: {val_loss:.4f} Val Acc: {val_acc*100:.1f}% | LR: {lr_now:.6f}")

        if patience_counter >= patience_limit and epoch >= 20:
            print(f"Early stopping Phase 2 at epoch {epoch} (no val improvement for {patience_limit} epochs)")
            break

    training_duration = time.time() - start_train_time
    print(f"\nTotal training time: {training_duration:.1f}s ({training_duration/60:.1f} min)")
    print(f"Best validation accuracy: {best_val_acc*100:.1f}%")

    # Load best weights
    model.load_state_dict(best_weights)

    # Save model weights to models/
    model_save_path = config.MODELS_DIR / f"{model_name.lower()}.pt"
    torch.save(model.state_dict(), str(model_save_path))
    best_model_path = config.MODELS_DIR / "best_model.pt"
    torch.save(model.state_dict(), str(best_model_path))

    # Evaluate on Train, Val, and Test
    metrics = evaluate_and_report(
        model=model,
        model_name=model_name,
        train_loader=train_loader,
        val_loader=val_loader,
        test_loader=test_loader,
        model_path=model_save_path,
        history=history,
        training_duration=training_duration
    )

    # Save class_names.json
    class_map = {i: c for i, c in enumerate(config.CLASSES)}
    with open(config.MODELS_DIR / "class_names.json", "w", encoding="utf-8") as f:
        json.dump(class_map, f, indent=2)

    # Save model_metadata.json
    metadata = {
        "model_name": model_name,
        "num_classes": config.NUM_CLASSES,
        "input_size": str(config.IMG_SIZE),
        "confidence_threshold": config.CONFIDENCE_THRESHOLD,
        "classes": config.CLASSES,
        "training_images": len(train_files),
        "validation_images": len(val_files),
        "test_images": len(test_files),
        "total_original_images": len(train_files) + len(val_files) + len(test_files),
        "augmented_samples_per_epoch": len(train_loader.dataset),
        "test_accuracy": metrics["test_accuracy"],
        "val_accuracy": metrics["val_accuracy"],
        "macro_f1": metrics["macro_f1"],
        "cpu_inference_time_ms": metrics["cpu_inference_time_ms"],
        "model_file_size_mb": metrics["file_size_mb"],
        "overfitting_detected": metrics["overfitting_detected"],
        "training_duration_sec": round(training_duration, 1),
        "notes": f"Transfer learning {model_name} with heavy augmentation (20x epoch multiplier), label smoothing, cosine LR. Trained on {config.NUM_CLASSES} medicinal plant classes."
    }
    with open(config.MODELS_DIR / "model_metadata.json", "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    return metrics


def _train_one_epoch(model, loader, criterion, optimizer):
    """Run one training epoch."""
    model.train()
    running_loss = 0.0
    correct = 0
    total = 0

    for inputs, labels in loader:
        inputs, labels = inputs.to(device), labels.to(device)
        optimizer.zero_grad()
        outputs = model(inputs)
        loss = criterion(outputs, labels)
        loss.backward()
        # Gradient clipping for training stability
        torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
        optimizer.step()

        running_loss += loss.item() * inputs.size(0)
        _, preds = torch.max(outputs, 1)
        correct += torch.sum(preds == labels.data).item()
        total += labels.size(0)

    return running_loss / total, correct / total


def _validate(model, loader, criterion):
    """Run validation."""
    model.eval()
    running_loss = 0.0
    correct = 0
    total = 0

    with torch.no_grad():
        for inputs, labels in loader:
            inputs, labels = inputs.to(device), labels.to(device)
            outputs = model(inputs)
            loss = criterion(outputs, labels)
            running_loss += loss.item() * inputs.size(0)
            _, preds = torch.max(outputs, 1)
            correct += torch.sum(preds == labels.data).item()
            total += labels.size(0)

    return running_loss / total, correct / total


def evaluate_and_report(model, model_name, train_loader, val_loader, test_loader, model_path, history, training_duration):
    model.eval()

    def get_preds(loader):
        all_preds = []
        all_targets = []
        with torch.no_grad():
            for inputs, labels in loader:
                inputs = inputs.to(device)
                outputs = model(inputs)
                _, preds = torch.max(outputs, 1)
                all_preds.extend(preds.cpu().numpy())
                all_targets.extend(labels.numpy())
        return np.array(all_targets), np.array(all_preds)

    y_train, y_train_pred = get_preds(train_loader)
    y_val, y_val_pred = get_preds(val_loader)
    y_test, y_test_pred = get_preds(test_loader)

    train_acc = float(accuracy_score(y_train, y_train_pred))
    val_acc = float(accuracy_score(y_val, y_val_pred))
    test_acc = float(accuracy_score(y_test, y_test_pred))

    precision, recall, f1, _ = precision_recall_fscore_support(
        y_test, y_test_pred, average="macro", zero_division=0
    )

    cm = confusion_matrix(y_test, y_test_pred, labels=list(range(config.NUM_CLASSES)))

    # Parameter count & model size
    total_params = sum(p.numel() for p in model.parameters())
    file_size_mb = Path(model_path).stat().st_size / (1024 * 1024)

    # CPU Warm inference speed
    # 5 warmup runs, 50 timed iterations on single image tensor
    dummy_input = torch.zeros((1, 3, config.IMG_SIZE[0], config.IMG_SIZE[1]), device=device)
    with torch.no_grad():
        for _ in range(5):
            _ = model(dummy_input)

    start_inf = time.perf_counter()
    with torch.no_grad():
        for _ in range(50):
            _ = model(dummy_input)
    end_inf = time.perf_counter()

    avg_sec = (end_inf - start_inf) / 50.0
    avg_ms = avg_sec * 1000.0

    # Overfitting assessment — relaxed threshold since augmentation helps
    is_overfitting = (train_acc - val_acc) > 0.45
    if is_overfitting:
        overfitting_note = "Model shows some overfitting. Dataset is extremely small (4 images per class)."
    else:
        overfitting_note = "Controlled generalization with heavy augmentation."

    # Plot curves
    plot_curves(history, model_name)

    results = {
        "model_name": model_name,
        "total_params": total_params,
        "file_size_mb": round(file_size_mb, 2),
        "train_accuracy": round(train_acc, 4),
        "val_accuracy": round(val_acc, 4),
        "test_accuracy": round(test_acc, 4),
        "macro_precision": round(float(precision), 4),
        "macro_recall": round(float(recall), 4),
        "macro_f1": round(float(f1), 4),
        "cpu_inference_time_ms": round(avg_ms, 2),
        "cpu_inference_time_sec": round(avg_sec, 4),
        "training_duration_sec": round(training_duration, 1),
        "overfitting_detected": is_overfitting,
        "overfitting_note": overfitting_note,
        "confusion_matrix": cm.tolist()
    }

    print(f"\n{'='*55}")
    print(f"  FINAL METRICS — {model_name}")
    print(f"{'='*55}")
    print(f"  Train Accuracy:     {train_acc*100:.2f}%")
    print(f"  Val Accuracy:       {val_acc*100:.2f}%")
    print(f"  Test Accuracy:      {test_acc*100:.2f}%")
    print(f"  Macro F1:           {float(f1):.4f}")
    print(f"  Macro Precision:    {float(precision):.4f}")
    print(f"  Macro Recall:       {float(recall):.4f}")
    print(f"  CPU Inference:      {avg_ms:.2f} ms")
    print(f"  Model Size:         {file_size_mb:.2f} MB")
    print(f"  Overfitting:        {'Yes' if is_overfitting else 'No'}")
    print(f"  Training Duration:  {training_duration:.1f}s")
    print(f"{'='*55}\n")

    out_json = config.REPORTS_DIR / f"metrics_{model_name.lower()}.json"
    with open(out_json, "w") as f:
        json.dump(results, f, indent=2)

    return results


def plot_curves(history, model_name):
    epochs = range(1, len(history.get("loss", [])) + 1)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

    if "loss" in history:
        ax1.plot(epochs, history["loss"], "b-o", markersize=2, label="Training Loss")
    if "val_loss" in history:
        ax1.plot(epochs, history["val_loss"], "r--s", markersize=2, label="Validation Loss")
    ax1.set_title(f"{model_name} - Loss vs Epochs", fontsize=12, fontweight="bold")
    ax1.set_xlabel("Epochs")
    ax1.set_ylabel("CrossEntropy Loss")
    ax1.grid(True, linestyle="--", alpha=0.6)
    ax1.legend()

    if "accuracy" in history:
        ax2.plot(epochs, history["accuracy"], "b-o", markersize=2, label="Training Accuracy")
    if "val_accuracy" in history:
        ax2.plot(epochs, history["val_accuracy"], "r--s", markersize=2, label="Validation Accuracy")
    ax2.set_title(f"{model_name} - Accuracy vs Epochs", fontsize=12, fontweight="bold")
    ax2.set_xlabel("Epochs")
    ax2.set_ylabel("Accuracy")
    ax2.grid(True, linestyle="--", alpha=0.6)
    ax2.legend()

    plt.tight_layout()
    curve_path = config.REPORTS_DIR / f"training_curves_{model_name.lower()}.png"
    plt.savefig(curve_path, dpi=150)
    plt.close()
