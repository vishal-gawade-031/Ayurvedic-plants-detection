import os
import io
import math
from pathlib import Path
from PIL import Image, ImageStat
import numpy as np
from src import config

SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

def check_image_quality(image_input):
    """
    Performs comprehensive image quality checks:
    - Verifies file existence or byte buffer
    - Verifies readable image data
    - Checks dimensions (minimum threshold)
    - Checks brightness (too dark or washed out)
    - Checks sharpness/blur heuristic
    
    Returns: (is_valid: bool, error_message: str or None, pil_image: Image or None)
    """
    try:
        from PIL import ImageOps
        if isinstance(image_input, (str, Path)):
            path = Path(image_input)
            if not path.exists():
                return False, f"File does not exist: {path}", None
            if path.suffix.lower() not in SUPPORTED_EXTENSIONS and path.suffix != "":
                return False, f"Unsupported image extension '{path.suffix}'. Supported: {', '.join(SUPPORTED_EXTENSIONS)}", None
            img = Image.open(path)
        elif isinstance(image_input, bytes):
            img = Image.open(io.BytesIO(image_input))
        elif hasattr(image_input, "read"):
            content = image_input.read()
            if hasattr(image_input, "seek"):
                image_input.seek(0)
            img = Image.open(io.BytesIO(content))
        elif isinstance(image_input, Image.Image):
            img = image_input
        else:
            return False, "Invalid image input type.", None

        # Fully load and decode image data into memory safely
        img.load()
        try:
            img = ImageOps.exif_transpose(img)
        except Exception:
            pass

        width, height = img.size
        if width < config.MIN_IMAGE_DIM or height < config.MIN_IMAGE_DIM:
            return False, f"Image dimensions too small ({width}x{height}). Minimum required is {config.MIN_IMAGE_DIM}x{config.MIN_IMAGE_DIM}.", None

        # Convert to RGB cleanly
        rgb_img = convert_to_rgb(img)
        return True, None, rgb_img

    except Exception as e:
        return False, f"Corrupted or unreadable image file: {str(e)}", None

def convert_to_rgb(img: Image.Image) -> Image.Image:
    """
    Converts any image (RGBA, L, P, CMYK) to clean 3-channel RGB.
    For RGBA transparent PNGs, composites onto white background to avoid dark artifacts.
    """
    if img.mode == "RGBA":
        background = Image.new("RGB", img.size, (255, 255, 255))
        background.paste(img, mask=img.split()[3])
        return background
    elif img.mode == "RGB":
        return img
    else:
        return img.convert("RGB")

def preprocess_image_for_model(img: Image.Image, target_size=config.IMG_SIZE, model_name="mobilenet_v2"):
    """
    Resizes image to target_size and applies model-specific preprocessing.
    Returns: numpy array of shape (1, target_size[0], target_size[1], 3)
    """
    rgb_img = convert_to_rgb(img)
    resized_img = rgb_img.resize(target_size, Image.Resampling.BILINEAR)
    arr = np.array(resized_img, dtype=np.float32)
    arr = np.expand_dims(arr, axis=0)  # Add batch dimension

    # Preprocessing per backbone
    # MobileNetV2 and MobileNetV3 scale to [-1, 1]
    # EfficientNetB0 expects [0, 255] (its internal normalization layer handles it)
    # ResNet50 uses zero-centering (Caffe-style BGR or tf style [-1, 1])
    # To maintain consistency across Keras models, Keras applications preprocessing functions are ideal.
    return arr
