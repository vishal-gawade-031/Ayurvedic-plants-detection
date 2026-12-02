import sys
import unittest
from pathlib import Path
from PIL import Image
import numpy as np

# Add project root to path
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from src import config
from src.preprocessing import check_image_quality, convert_to_rgb
from database.db import get_plant_info

class TestAyurLeafPipeline(unittest.TestCase):

    def test_database_lookup_valid(self):
        info = get_plant_info("Neem")
        self.assertTrue(info["found"])
        self.assertEqual(info["plant_name"], "Neem")
        self.assertIn("Azadirachta indica", info["botanical_name"])
        self.assertIn("Meliaceae", info["family"])

    def test_database_lookup_unknown(self):
        info = get_plant_info("NonExistentPlant123")
        self.assertFalse(info["found"])
        self.assertIn("Information not available", info["botanical_name"])

    def test_rgba_to_rgb_conversion(self):
        # Create dummy RGBA image with transparent pixel
        rgba = Image.new("RGBA", (100, 100), (0, 255, 0, 128))
        rgb = convert_to_rgb(rgba)
        self.assertEqual(rgb.mode, "RGB")
        self.assertEqual(rgb.size, (100, 100))

    def test_image_quality_small_image_rejected(self):
        tiny = Image.new("RGB", (30, 30), (255, 255, 255))
        is_valid, err, _ = check_image_quality(tiny)
        self.assertFalse(is_valid)
        self.assertIn("too small", err)

    def test_image_quality_valid_sample(self):
        # Test on one of actual dataset images
        sample_path = config.DATASET_DIR / "Neem" / "Kadunimb_1.png"
        if sample_path.exists():
            is_valid, err, img = check_image_quality(sample_path)
            self.assertTrue(is_valid)
            self.assertIsNotNone(img)

if __name__ == "__main__":
    unittest.main()
