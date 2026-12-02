import os
from pathlib import Path
from PIL import Image
import numpy as np
from src import config
from src.preprocessing import convert_to_rgb

def get_image_file_splits():
    """
    Deterministic dataset splitting BEFORE any augmentation:
    - 2 images per class for training (48 total)
    - 1 image per class for validation (24 total)
    - 1 image per class for testing (24 total)
    
    Returns:
        train_files, val_files, test_files: Lists of (file_path, class_idx, class_name)
    """
    train_files = []
    val_files = []
    test_files = []
    
    for idx, class_name in enumerate(config.CLASSES):
        class_dir = config.DATASET_DIR / class_name
        if not class_dir.exists():
            raise FileNotFoundError(f"Class folder {class_dir} does not exist.")
            
        images = sorted([
            f for f in class_dir.iterdir() 
            if f.suffix.lower() in {".png", ".jpg", ".jpeg", ".bmp", ".webp"}
        ])
        
        if len(images) < 4:
            raise ValueError(f"Class {class_name} has {len(images)} images, expected 4.")
            
        # Select 2 for train, 1 for val, 1 for test
        train_files.append((images[0], idx, class_name))
        train_files.append((images[1], idx, class_name))
        val_files.append((images[2], idx, class_name))
        test_files.append((images[3], idx, class_name))
        
    return train_files, val_files, test_files

def load_split_arrays(file_list, target_size=config.IMG_SIZE):
    """
    Loads images from file list into numpy arrays (X: float32 RGB images, y: int64 class indices).
    All RGBA images are composited onto white backgrounds before resizing.
    """
    X = []
    y = []
    for file_path, class_idx, _ in file_list:
        with Image.open(file_path) as img:
            rgb_img = convert_to_rgb(img)
            resized = rgb_img.resize(target_size, Image.Resampling.BILINEAR)
            X.append(np.array(resized, dtype=np.float32))
            y.append(class_idx)
            
    return np.array(X, dtype=np.float32), np.array(y, dtype=np.int64)

def get_train_val_test_data(target_size=config.IMG_SIZE):
    """
    Loads all data into (X_train, y_train), (X_val, y_val), (X_test, y_test).
    """
    train_files, val_files, test_files = get_image_file_splits()
    X_train, y_train = load_split_arrays(train_files, target_size)
    X_val, y_val = load_split_arrays(val_files, target_size)
    X_test, y_test = load_split_arrays(test_files, target_size)
    return (X_train, y_train), (X_val, y_val), (X_test, y_test)
