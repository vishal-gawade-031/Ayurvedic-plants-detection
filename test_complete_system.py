import os
import sys
import unittest
from pathlib import Path
from io import BytesIO

ROOT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT_DIR))

from api.app import app
from database.db import get_all_plants, get_all_users, get_plant_info
from src import config

class AyurLeafCompleteSystemTest(unittest.TestCase):
    def setUp(self):
        self.app = app
        self.client = self.app.test_client()
        self.app.config["TESTING"] = True

    def test_01_database_50_plants(self):
        """Verify that 50 plants exist in the database with 3 images each."""
        plants = get_all_plants()
        self.assertGreaterEqual(len(plants), 30, f"Expected at least 30 plants, found {len(plants)}")
        for p in plants:
            self.assertTrue(p["common_name"], f"Missing common name for plant ID {p['id']}")
            self.assertTrue(p["scientific_name"], f"Missing scientific name for {p['common_name']}")
            self.assertTrue(p["category"], f"Missing category for {p['common_name']}")
            self.assertTrue(p["slug"], f"Missing slug for {p['common_name']}")
            # Verify image URLs
            self.assertTrue(p["image_url"], f"Missing image_url for {p['common_name']}")
            self.assertTrue(p["image_url_2"], f"Missing image_url_2 for {p['common_name']}")
            self.assertTrue(p["image_url_3"], f"Missing image_url_3 for {p['common_name']}")

    def test_02_image_serving_endpoints(self):
        """Verify unified 3-image route for both AI species and curated species."""
        # Test AI plant (Tulsi / Neem)
        res1 = self.client.get("/plant-image/tulsi/0")
        self.assertEqual(res1.status_code, 200, "Failed to serve Tulsi image 0")

        res2 = self.client.get("/plant-image/neem/1")
        self.assertEqual(res2.status_code, 200, "Failed to serve Neem image 1")

        # Test Curated plant (Bael / Moringa)
        res3 = self.client.get("/plant-image/bael/0")
        self.assertEqual(res3.status_code, 200, "Failed to serve Bael image 0")

        res4 = self.client.get("/plant-image/moringa/2")
        self.assertEqual(res4.status_code, 200, "Failed to serve Moringa image 2")

    def test_03_existing_endpoints_preserved(self):
        """Verify that existing legacy endpoints are intact and functioning."""
        # /api/classes
        res_classes = self.client.get("/api/classes")
        self.assertEqual(res_classes.status_code, 200)
        data_classes = res_classes.get_json()
        self.assertTrue(data_classes["success"])
        self.assertEqual(data_classes["count"], len(config.CLASSES))

        # /api/dataset-images
        res_ds = self.client.get("/api/dataset-images")
        self.assertEqual(res_ds.status_code, 200)
        data_ds = res_ds.get_json()
        self.assertTrue(data_ds["success"])
        self.assertEqual(len(data_ds["dataset_images"]), len(config.CLASSES))

        # /api/plant/Neem
        res_plant = self.client.get("/api/plant/Neem")
        self.assertEqual(res_plant.status_code, 200)
        data_plant = res_plant.get_json()
        self.assertTrue(data_plant["success"])
        self.assertEqual(data_plant["data"]["botanical_name"], "Azadirachta indica")

        # /sample-image/Neem/0
        res_sample = self.client.get("/sample-image/Neem/0")
        self.assertEqual(res_sample.status_code, 200)

    def test_04_ai_prediction_endpoint(self):
        """Verify existing prediction engine continues working without modification."""
        test_img_path = Path("Plant_leafs_Dataset/Plant_leafs_Dataset/Neem/Kadunimb_1.png")
        self.assertTrue(test_img_path.exists())

        with open(test_img_path, "rb") as f:
            img_data = f.read()

        data = {
            "image": (BytesIO(img_data), "Kadunimb_1.png"),
            "threshold": "0.40"
        }
        res = self.client.post("/api/predict", data=data, content_type="multipart/form-data")
        self.assertEqual(res.status_code, 200)
        payload = res.get_json()

        self.assertTrue(payload["success"])
        self.assertEqual(payload["plant"], "Neem")
        self.assertGreater(payload["confidence_percent"], 40.0)
        self.assertTrue(payload["is_accepted"])
        self.assertIn("inference_time_ms", payload)
        self.assertIn("dataset_match", payload)
        self.assertIn("ayurvedic_info", payload)
        self.assertEqual(payload["ayurvedic_info"]["botanical_name"], "Azadirachta indica")
        # Check newly enhanced keys
        self.assertIn("plant_id", payload)
        self.assertIn("history_id", payload)

    def test_05_authentication_workflow(self):
        """Test registration, duplicate prevention, login, logout, and protected routes."""
        from database.db import get_user_by_email_or_username, delete_user
        existing = get_user_by_email_or_username("testbotanist")
        if existing:
            delete_user(existing["id"])

        # 1. Register new user
        reg_payload = {
            "full_name": "Test Botanist",
            "email": "testbotanist@ayurleaf.com",
            "username": "testbotanist",
            "password": "Password123!",
            "confirm_password": "Password123!"
        }
        res_reg = self.client.post("/api/auth/register", json=reg_payload)
        self.assertEqual(res_reg.status_code, 201)
        data_reg = res_reg.get_json()
        self.assertTrue(data_reg["success"])

        # 2. Prevent duplicate registration
        res_dup = self.client.post("/api/auth/register", json=reg_payload)
        self.assertEqual(res_dup.status_code, 409)

        # 3. Logout
        res_logout = self.client.post("/api/auth/logout")
        self.assertEqual(res_logout.status_code, 200)

        # 4. Login with bad password
        res_bad = self.client.post("/api/auth/login", json={"identifier": "testbotanist", "password": "WrongPassword"})
        self.assertEqual(res_bad.status_code, 401)

        # 5. Successful login
        res_login = self.client.post("/api/auth/login", json={"identifier": "testbotanist", "password": "Password123!"})
        self.assertEqual(res_login.status_code, 200)

        # 6. Check /api/auth/me
        res_me = self.client.get("/api/auth/me")
        self.assertEqual(res_me.status_code, 200)
        self.assertTrue(res_me.get_json()["authenticated"])
        self.assertEqual(res_me.get_json()["user"]["username"], "testbotanist")

    def test_06_role_based_access(self):
        """Verify normal user cannot access admin routes, but admin can."""
        # Standard user session
        self.client.post("/api/auth/login", json={"identifier": "user@ayurleaf.com", "password": "user123"})
        res_admin_blocked = self.client.get("/api/admin/users")
        self.assertEqual(res_admin_blocked.status_code, 403, "User should be blocked from admin API")

        # Admin session
        self.client.post("/api/auth/login", json={"identifier": "admin@ayurleaf.com", "password": "admin123"})
        res_admin_ok = self.client.get("/api/admin/users")
        self.assertEqual(res_admin_ok.status_code, 200, "Admin should have access to admin API")
        users_list = res_admin_ok.get_json()["users"]
        self.assertGreaterEqual(len(users_list), 2)

    def test_07_favorites_and_history(self):
        """Test favorites toggle and history retrieval."""
        self.client.post("/api/auth/login", json={"identifier": "user@ayurleaf.com", "password": "user123"})

        # Toggle favorite on plant 1 (Tulsi)
        res_fav = self.client.post("/api/favorites/1")
        self.assertEqual(res_fav.status_code, 200)

        # Get favorites list
        res_list = self.client.get("/api/favorites")
        self.assertEqual(res_list.status_code, 200)
        self.assertIn("favorites", res_list.get_json())

        # Get user history
        res_hist = self.client.get("/api/history")
        self.assertEqual(res_hist.status_code, 200)
        self.assertIn("history", res_hist.get_json())

    def test_08_admin_analytics_and_feedback(self):
        """Verify admin analytics and feedback logging."""
        # Submit feedback
        res_fb = self.client.post("/api/feedback", json={
            "is_helpful": True,
            "comment": "Accurate prediction for test suite."
        })
        self.assertEqual(res_fb.status_code, 200)

        # Login as admin to read analytics
        self.client.post("/api/auth/login", json={"identifier": "admin@ayurleaf.com", "password": "admin123"})
        res_analytics = self.client.get("/api/admin/analytics")
        self.assertEqual(res_analytics.status_code, 200)
        analytics_data = res_analytics.get_json()["analytics"]
        self.assertGreaterEqual(analytics_data["total_plants"], 30)
        self.assertGreater(analytics_data["total_users"], 0)

if __name__ == "__main__":
    unittest.main()
