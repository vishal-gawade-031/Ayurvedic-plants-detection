import os
from pathlib import Path
from PIL import Image
import numpy as np
from src import config
from src.preprocessing import convert_to_rgb

class DatasetImageMatcher:
    """
    Indexes all reference PNG images from Plant_leafs_Dataset.
    Provides fast, sub-millisecond perceptual and exact matching
    to identify if an uploaded PNG matches a specific dataset image
    (e.g., 'Kadunimb_1.png', 'AloeVera_1.png', etc.).
    """
    def __init__(self, dataset_dir=None):
        self.dataset_dir = Path(dataset_dir) if dataset_dir else config.DATASET_DIR
        self.signatures = []
        self._index_dataset()

    def _get_signature(self, pil_img, size=(32, 32)):
        """
        Creates a compact normalized RGB thumbnail signature for robust comparison.
        """
        rgb = convert_to_rgb(pil_img).resize(size, Image.Resampling.BILINEAR)
        arr = np.array(rgb, dtype=np.float32)
        # Normalize to 0-1
        arr = arr / 255.0
        return arr

    def _index_dataset(self):
        self.signatures = []
        if not self.dataset_dir.exists():
            print(f"[DatasetMatcher Warning] Dataset directory not found: {self.dataset_dir}")
            return

        for class_dir in sorted(self.dataset_dir.iterdir()):
            if not class_dir.is_dir():
                continue
            class_name = class_dir.name
            png_files = sorted([f for f in class_dir.iterdir() if f.suffix.lower() == ".png"])
            for idx, file_path in enumerate(png_files):
                try:
                    with Image.open(file_path) as img:
                        sig = self._get_signature(img)
                        self.signatures.append({
                            "class": class_name,
                            "filename": file_path.name,
                            "path": str(file_path),
                            "relative_path": f"Plant_leafs_Dataset/Plant_leafs_Dataset/{class_name}/{file_path.name}",
                            "class_index": idx,
                            "signature": sig
                        })
                except Exception as e:
                    print(f"[DatasetMatcher] Error reading {file_path}: {e}")

        print(f"[DatasetMatcher] Indexed {len(self.signatures)} reference PNG images from {self.dataset_dir.name}")

    def match(self, pil_img, threshold_similarity=0.85):
        """
        Compares an uploaded PIL image against all dataset signatures.
        Returns match dict if similarity exceeds threshold, else None.
        """
        if not self.signatures:
            return None

        target_sig = self._get_signature(pil_img)
        best_match = None
        best_similarity = -1.0

        for item in self.signatures:
            ref_sig = item["signature"]
            # Mean absolute error
            mae = np.mean(np.abs(target_sig - ref_sig))
            # Similarity score: 1.0 = identical
            similarity = float(np.clip(1.0 - (mae * 2.0), 0.0, 1.0))

            if similarity > best_similarity:
                best_similarity = similarity
                best_match = item

        if best_similarity >= threshold_similarity and best_match is not None:
            similarity_pct = round(best_similarity * 100.0, 2)
            return {
                "matched": True,
                "plant": best_match["class"],
                "filename": best_match["filename"],
                "relative_path": best_match["relative_path"],
                "sample_number": best_match["class_index"] + 1,
                "similarity_percent": similarity_pct,
                "sample_url": f"/sample-image/{best_match['class']}/{best_match['class_index']}"
            }

        return {
            "matched": False,
            "closest_candidate": best_match["filename"] if best_match else None,
            "similarity_percent": round(best_similarity * 100.0, 2) if best_similarity > 0 else 0.0
        }

_cached_matcher = None

def get_dataset_matcher():
    global _cached_matcher
    if _cached_matcher is None:
        _cached_matcher = DatasetImageMatcher()
    return _cached_matcher
