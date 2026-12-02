import unittest
import io
from pathlib import Path
from PIL import Image

from api.app import app
from database.db import get_plant_by_slug, delete_plant

class AdminPlantPhotosTest(unittest.TestCase):
    def setUp(self):
        self.app = app
        self.client = self.app.test_client()
        self.app.config["TESTING"] = True

    def create_dummy_image(self, color=(100, 200, 100)):
        img = Image.new("RGB", (100, 100), color=color)
        buf = io.BytesIO()
        img.save(buf, format="JPEG")
        buf.seek(0)
        return buf

    def test_01_unauthenticated_user_cannot_add_plant(self):
        """Unauthenticated requests must be rejected."""
        res = self.client.post("/api/admin/plants", data={
            "common_name": "Test Herb",
            "scientific_name": "Herba testus",
            "local_name": "Test",
            "category": "Herbs",
            "description": "Desc",
            "traditional_uses": "Uses",
            "medicinal_parts": "Leaves"
        })
        self.assertEqual(res.status_code, 403)

    def test_02_regular_user_cannot_add_plant(self):
        """Regular users without admin role must be rejected."""
        self.client.post("/api/auth/login", json={"identifier": "user@ayurleaf.com", "password": "user123"})
        res = self.client.post("/api/admin/plants", data={
            "common_name": "Test Herb",
            "scientific_name": "Herba testus",
            "local_name": "Test",
            "category": "Herbs",
            "description": "Desc",
            "traditional_uses": "Uses",
            "medicinal_parts": "Leaves"
        })
        self.assertEqual(res.status_code, 403)
        self.assertIn("Admin privileges required", res.get_json().get("error", ""))

    def test_03_admin_adding_plant_requires_at_least_four_photos(self):
        """Admin attempting to add a plant with fewer than 4 photos must be rejected."""
        self.client.post("/api/auth/login", json={"identifier": "admin@ayurleaf.com", "password": "admin123"})
        
        # Test with 0 photos
        res_0 = self.client.post("/api/admin/plants", data={
            "common_name": "Test Herb No Photos",
            "scientific_name": "Herba nophotos",
            "local_name": "No Photo",
            "category": "Herbs",
            "description": "Morphology",
            "traditional_uses": "Uses",
            "medicinal_parts": "Leaves"
        })
        self.assertEqual(res_0.status_code, 400)
        self.assertIn("At least 4 photos", res_0.get_json().get("error", ""))

        # Test with 3 photos (still less than 4)
        data_3 = {
            "common_name": "Test Herb Three Photos",
            "scientific_name": "Herba threephotos",
            "local_name": "Three Photos",
            "category": "Herbs",
            "description": "Morphology",
            "traditional_uses": "Uses",
            "medicinal_parts": "Leaves",
            "photo_1": (self.create_dummy_image(), "photo1.jpg"),
            "photo_2": (self.create_dummy_image(), "photo2.jpg"),
            "photo_3": (self.create_dummy_image(), "photo3.jpg"),
        }
        res_3 = self.client.post("/api/admin/plants", data=data_3, content_type="multipart/form-data")
        self.assertEqual(res_3.status_code, 400)
        self.assertIn("At least 4 photos of the plant are required", res_3.get_json().get("error", ""))

    def test_04_admin_can_successfully_add_plant_with_four_photos(self):
        """Admin successfully adds a plant when 4 photos and all monograph fields are provided."""
        self.client.post("/api/auth/login", json={"identifier": "admin@ayurleaf.com", "password": "admin123"})

        # Clean up if existing
        test_slug = "ashoka-vrindavan"
        existing = get_plant_by_slug(test_slug)
        if existing:
            delete_plant(existing["id"])

        data_4 = {
            "common_name": "Ashoka Vrindavan",
            "scientific_name": "Saraca asoca var. indica",
            "local_name": "अशोक / Sita Ashok",
            "category": "Trees",
            "medicinal_parts": "Stem bark, dried flowers, seeds",
            "description": "A magnificent sacred rainforest tree renowned in traditional Ayurvedic pharmacopoeia for female hormonal equilibrium.",
            "traditional_uses": "Premier uterine tonic (Garbhashaya balya), regulates menstrual rhythm, purifies Rakta dosha.",
            "traditional_preparation": "Ashokarishta (fermented tonic), Kashayam (bark decoction), Churna.",
            "precautions": "Avoid during active pregnancy without qualified physician direction.",
            "reference_sources": "Ayurvedic Pharmacopoeia of India, Part I, Vol. I; Charaka Samhita.",
            "photo_1": (self.create_dummy_image((34, 139, 34)), "ashoka_leaf.jpg"),
            "photo_2": (self.create_dummy_image((255, 69, 0)), "ashoka_flower.jpg"),
            "photo_3": (self.create_dummy_image((46, 139, 87)), "ashoka_tree.jpg"),
            "photo_4": (self.create_dummy_image((139, 69, 19)), "ashoka_bark.jpg"),
        }

        res = self.client.post("/api/admin/plants", data=data_4, content_type="multipart/form-data")
        self.assertEqual(res.status_code, 201)
        res_json = res.get_json()
        self.assertTrue(res_json["success"])
        self.assertIn("plant_id", res_json)
        new_plant_id = res_json["plant_id"]

        # Verify plant exists in database
        plant_db = get_plant_by_slug(res_json["slug"])
        self.assertIsNotNone(plant_db)
        self.assertEqual(plant_db["common_name"], "Ashoka Vrindavan")
        self.assertTrue(plant_db["image_url"])
        self.assertTrue(plant_db["image_url_2"])
        self.assertTrue(plant_db["image_url_3"])
        self.assertTrue(plant_db["image_url_4"])

        # Verify all 4 images can be served via /plant-image/<slug>/<idx>
        res_img0 = self.client.get(f"/plant-image/{plant_db['slug']}/0")
        self.assertEqual(res_img0.status_code, 200, "Image 0 should return 200")

        res_img1 = self.client.get(f"/plant-image/{plant_db['slug']}/1")
        self.assertEqual(res_img1.status_code, 200, "Image 1 should return 200")

        res_img2 = self.client.get(f"/plant-image/{plant_db['slug']}/2")
        self.assertEqual(res_img2.status_code, 200, "Image 2 should return 200")

        res_img3 = self.client.get(f"/plant-image/{plant_db['slug']}/3")
        self.assertEqual(res_img3.status_code, 200, "Image 3 should return 200")

        # Cleanup test plant
        delete_plant(new_plant_id)

if __name__ == "__main__":
    unittest.main()
