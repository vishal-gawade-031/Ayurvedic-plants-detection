import unittest
from pathlib import Path
import io
import math
from PIL import Image, ImageFilter
import numpy as np

import sys
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from src import config
from src.confidence import (
    evaluate_confidence,
    get_confidence_result_text,
    get_confidence_display_message
)
from src.predictor import get_predictor
from api.app import app


class TestConfidenceBasedPlantIdentification(unittest.TestCase):
    """
    Comprehensive test suite for Confidence-Based Plant Identification Messages.
    Validates all 4 confidence ranges, boundary values, error handling,
    suppression of plant details below 40%, and live prediction pipelines.
    """

    def test_required_table_cases(self):
        """
        Verify all 8 test cases from Section 5 Testing Requirements table:
        | Confidence | Expected result |
        |---:|---|
        | 100% | Identified plant: Neem |
        | 80%  | Identified plant: Neem |
        | 79%  | Predicted plant: Neem (lower confidence) |
        | 50%  | Predicted plant: Neem (lower confidence) |
        | 49%  | Looks like Neem, but confidence is low. |
        | 40%  | Looks like Neem, but confidence is low. |
        | 39%  | Please provide a clear image as input. |
        | 25%  | Please provide a clear image as input. |
        """
        table_cases = [
            (100.0, "Identified plant: Neem"),
            (80.0,  "Identified plant: Neem"),
            (79.0,  "Predicted plant: Neem (lower confidence)"),
            (50.0,  "Predicted plant: Neem (lower confidence)"),
            (49.0,  "Looks like Neem, but confidence is low."),
            (40.0,  "Looks like Neem, but confidence is low."),
            (39.0,  "Please provide a clear image as input."),
            (25.0,  "Please provide a clear image as input."),
        ]

        for conf, expected_result in table_cases:
            with self.subTest(conf=conf, expected=expected_result):
                result = get_confidence_result_text("Neem", conf, is_percentage=True)
                self.assertEqual(result, expected_result)

    def test_probability_inputs_converted_to_percentage(self):
        """
        Verify model probabilities in [0.0 - 1.0] are correctly converted to percentages without double multiplication.
        """
        # 0.9567 -> 95.67%
        res1 = evaluate_confidence("Neem", 0.9567)
        self.assertEqual(res1["result_text"], "Identified plant: Neem")
        self.assertEqual(res1["display_message"], "Identified plant: Neem (95.67% confidence)")
        self.assertEqual(res1["confidence_percent"], 95.67)
        self.assertTrue(res1["is_accepted"])

        # 0.6725 -> 67.25%
        res2 = evaluate_confidence("Neem", 0.6725)
        self.assertEqual(res2["result_text"], "Predicted plant: Neem (lower confidence)")
        self.assertEqual(res2["display_message"], "Predicted plant: Neem (67.25% confidence)")
        self.assertEqual(res2["confidence_percent"], 67.25)
        self.assertTrue(res2["is_accepted"])

        # 0.4532 -> 45.32%
        res3 = evaluate_confidence("Neem", 0.4532)
        self.assertEqual(res3["result_text"], "Looks like Neem, but confidence is low.")
        self.assertEqual(res3["display_message"], "Looks like Neem, but confidence is low. (45.32% confidence)")
        self.assertEqual(res3["confidence_percent"], 45.32)
        self.assertTrue(res3["is_accepted"])

        # 0.3520 -> 35.20% (below 40%)
        res4 = evaluate_confidence("Neem", 0.3520)
        self.assertEqual(res4["result_text"], "Please provide a clear image as input.")
        self.assertEqual(res4["display_message"], "Please provide a clear image as input.")
        self.assertIsNone(res4["plant"])
        self.assertFalse(res4["is_accepted"])

    def test_boundary_values(self):
        """
        Verify exact boundary behavior:
        - 80% belongs to range 1
        - 79.99% belongs to range 2
        - 50% belongs to range 2
        - 49.99% belongs to range 3
        - 40% belongs to range 3
        - 39.99% belongs to range 4
        """
        # 80.0% -> Range 1
        res_80 = evaluate_confidence("Tulshi", 80.0, is_percentage=True)
        self.assertEqual(res_80["range_id"], 1)
        self.assertEqual(res_80["result_text"], "Identified plant: Tulshi")

        # 79.99% -> Range 2
        res_79_99 = evaluate_confidence("Tulshi", 79.99, is_percentage=True)
        self.assertEqual(res_79_99["range_id"], 2)
        self.assertEqual(res_79_99["result_text"], "Predicted plant: Tulshi (lower confidence)")

        # 50.0% -> Range 2
        res_50 = evaluate_confidence("Tulshi", 50.0, is_percentage=True)
        self.assertEqual(res_50["range_id"], 2)
        self.assertEqual(res_50["result_text"], "Predicted plant: Tulshi (lower confidence)")

        # 49.99% -> Range 3
        res_49_99 = evaluate_confidence("Tulshi", 49.99, is_percentage=True)
        self.assertEqual(res_49_99["range_id"], 3)
        self.assertEqual(res_49_99["result_text"], "Looks like Tulshi, but confidence is low.")

        # 40.0% -> Range 3
        res_40 = evaluate_confidence("Tulshi", 40.0, is_percentage=True)
        self.assertEqual(res_40["range_id"], 3)
        self.assertEqual(res_40["result_text"], "Looks like Tulshi, but confidence is low.")

        # 39.99% -> Range 4
        res_39_99 = evaluate_confidence("Tulshi", 39.99, is_percentage=True)
        self.assertEqual(res_39_99["range_id"], 4)
        self.assertEqual(res_39_99["result_text"], "Please provide a clear image as input.")
        self.assertIsNone(res_39_99["plant"])

    def test_dynamic_plant_name_replacement(self):
        """
        Verify that plant name is dynamically replaced for any predicted species (not just Neem).
        """
        plants = ["Tulshi", "AloeVera", "Amla", "Ashwagandh", "Turmeric", "Brahmi"]
        for p in plants:
            self.assertEqual(get_confidence_result_text(p, 92.0, is_percentage=True), f"Identified plant: {p}")
            self.assertEqual(get_confidence_result_text(p, 65.0, is_percentage=True), f"Predicted plant: {p} (lower confidence)")
            self.assertEqual(get_confidence_result_text(p, 42.0, is_percentage=True), f"Looks like {p}, but confidence is low.")
            self.assertEqual(get_confidence_result_text(p, 30.0, is_percentage=True), "Please provide a clear image as input.")

    def test_below_40_suppresses_plant_details(self):
        """
        Verify that below 40% confidence:
        - No plant name is provided as an identified result
        - No misleading plant details or medicinal info are returned
        - Diagnostic info is clearly separated
        """
        res = evaluate_confidence("Neem", 35.0, is_percentage=True)
        self.assertIsNone(res["plant"])
        self.assertFalse(res["is_accepted"])
        self.assertEqual(res["result_text"], "Please provide a clear image as input.")
        self.assertIsNotNone(res["diagnostic"])
        self.assertEqual(res["diagnostic"]["diagnostic_confidence_percent"], 35.0)

    def test_non_finite_confidence_handled_gracefully(self):
        """
        Verify invalid / non-finite inputs (NaN, Inf, None) do not crash the system.
        """
        for bad_val in [float("nan"), float("inf"), float("-inf"), None]:
            res = evaluate_confidence("Neem", bad_val)
            self.assertEqual(res["result_text"], "Please provide a clear image as input.")
            self.assertFalse(res["is_accepted"])
            self.assertIsNone(res["plant"])

    def test_live_genuine_plant_high_confidence(self):
        """
        Verify genuine plant image with high confidence (>= 80%) returns Range 1 format and full details.
        """
        predictor = get_predictor()
        sample_path = config.DATASET_DIR / "AloeVera" / "AloeVera_1.png"
        if not sample_path.exists():
            self.skipTest("Dataset sample AloeVera_1.png not found")

        result = predictor.predict(sample_path)
        self.assertTrue(result["success"])
        self.assertEqual(result["plant"], "AloeVera")
        self.assertGreaterEqual(result["confidence_percent"], 80.0)
        self.assertEqual(result["result_text"], "Identified plant: AloeVera")
        self.assertTrue(result["is_accepted"])
        self.assertIsNotNone(result["ayurvedic_info"])
        self.assertTrue(result["ayurvedic_info"]["found"])

    def test_live_genuine_plant_moderate_confidence(self):
        """
        Verify genuine plant image with moderate confidence (50% to <80%) returns Range 2 format.
        """
        predictor = get_predictor()
        sample_path = config.DATASET_DIR / "Neem" / "Kadunimb_1.png"
        if not sample_path.exists():
            self.skipTest("Dataset sample Kadunimb_1.png not found")

        result = predictor.predict(sample_path, use_dataset_matching=False)
        self.assertTrue(result["success"])
        self.assertEqual(result["plant"], "Neem")
        self.assertGreaterEqual(result["confidence_percent"], 50.0)
        self.assertLess(result["confidence_percent"], 80.0)
        self.assertEqual(result["result_text"], "Predicted plant: Neem (lower confidence)")
        self.assertTrue(result["is_accepted"])
        self.assertIsNotNone(result["ayurvedic_info"])

    def test_live_blurry_or_uniform_noise_image(self):
        """
        Test artificial uniform image where classification confidence is challenged.
        Confirms confidence rules are enforced and details are suppressed if below 40%.
        """
        predictor = get_predictor()
        # Create solid gray image
        gray_img = Image.new("RGB", (224, 224), (128, 128, 128))
        result = predictor.predict(gray_img)

        self.assertTrue(result["success"])
        if result["confidence_percent"] < 40.0:
            self.assertIsNone(result["plant"])
            self.assertIsNone(result["ayurvedic_info"])
            self.assertEqual(result["result_text"], "Please provide a clear image as input.")
            self.assertFalse(result["is_accepted"])
        elif result["confidence_percent"] < 50.0:
            self.assertEqual(result["result_text"], f"Looks like {result['plant']}, but confidence is low.")
            self.assertTrue(result["is_accepted"])
        elif result["confidence_percent"] < 80.0:
            self.assertEqual(result["result_text"], f"Predicted plant: {result['plant']} (lower confidence)")
            self.assertTrue(result["is_accepted"])
        else:
            self.assertEqual(result["result_text"], f"Identified plant: {result['plant']}")

    def test_flask_api_predict_endpoint(self):
        """
        Integration test for POST /api/predict Flask endpoint.
        """
        client = app.test_client()
        sample_path = config.DATASET_DIR / "AloeVera" / "AloeVera_1.png"
        if not sample_path.exists():
            self.skipTest("Dataset sample AloeVera_1.png not found")

        with open(sample_path, "rb") as f:
            data = {
                "image": (io.BytesIO(f.read()), "AloeVera_1.png")
            }
            res = client.post("/api/predict", data=data, content_type="multipart/form-data")

        self.assertEqual(res.status_code, 200)
        payload = res.get_json()
        self.assertTrue(payload["success"])
        self.assertEqual(payload["plant"], "AloeVera")
        self.assertEqual(payload["result_text"], "Identified plant: AloeVera")
        self.assertTrue(payload["is_accepted"])
        self.assertIsNotNone(payload["ayurvedic_info"])

    def test_flask_api_predict_missing_image(self):
        """
        Verify /api/predict handles missing image upload gracefully.
        """
        client = app.test_client()
        res = client.post("/api/predict", data={})
        self.assertEqual(res.status_code, 400)
        payload = res.get_json()
        self.assertFalse(payload["success"])
        self.assertIn("No image field found", payload["error"])


if __name__ == "__main__":
    unittest.main()
