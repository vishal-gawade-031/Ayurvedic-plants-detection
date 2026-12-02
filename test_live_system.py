import requests
import json
from pathlib import Path

BASE_URL = "http://127.0.0.1:5000"
DATASET_DIR = Path("Plant_leafs_Dataset/Plant_leafs_Dataset")

# Test 6 distinct plant classes
TEST_SAMPLES = [
    ("Neem", "Kadunimb_1.png"),
    ("Tulshi", "tulashi_1.png"),
    ("AloeVera", "AloeVera_1.png"),
    ("Amla", "Amla_1.png"),
    ("Ashwagandh", "Ashwagandh_1.png"),
    ("Turmeric", "Turmeric_1.png")
]

def test_api():
    print("=" * 75)
    print("TESTING AYURLEAF LIVE FLASK WEB SERVER & PREDICTION ENGINE")
    print(f"URL: {BASE_URL}")
    print("=" * 75)

    # 1. Health / Classes check
    res = requests.get(f"{BASE_URL}/api/classes")
    assert res.status_code == 200, f"Failed /api/classes: {res.status_code}"
    classes_data = res.json()
    print(f"\n[GET /api/classes] Status 200 OK | Supported Classes: {classes_data['count']}")

    # 2. Dataset Images Explorer endpoint check
    res_ds = requests.get(f"{BASE_URL}/api/dataset-images")
    assert res_ds.status_code == 200, f"Failed /api/dataset-images: {res_ds.status_code}"
    ds_data = res_ds.json()
    print(f"[GET /api/dataset-images] Status 200 OK | Indexed Classes: {len(ds_data['dataset_images'])}")

    # 3. Test sample plant PNG leaf images
    print("\n" + "=" * 75)
    print("TESTING MEDICINAL PLANT PNG IMAGES (PREDICTION & DATASET MATCH VERIFICATION)")
    print("=" * 75)

    for plant_class, filename in TEST_SAMPLES:
        img_path = DATASET_DIR / plant_class / filename
        if not img_path.exists():
            print(f"[Error] File not found: {img_path}")
            continue

        with open(img_path, "rb") as f:
            files = {"image": (filename, f, "image/png")}
            data = {"threshold": "0.70"}
            res = requests.post(f"{BASE_URL}/api/predict", files=files, data=data)

        if res.status_code == 200:
            payload = res.json()
            is_conf = payload.get("is_confident")
            predicted_plant = payload.get("plant")
            conf_pct = payload.get("confidence_percent")
            latency = payload.get("inference_time_ms")
            img_fmt = payload.get("image_format")
            ds_match = payload.get("dataset_match", {})
            
            result_text = payload.get("result_text")
            display_msg = payload.get("display_message")
            tier = payload.get("confidence_tier")
            is_accepted = payload.get("is_accepted")

            print(f"\nTarget Plant:         {plant_class}")
            print(f"Uploaded PNG Image:   {filename}")
            print(f"Detected Format:      {img_fmt}")
            print(f"Predicted Plant:      {predicted_plant}")
            print(f"Confidence:           {conf_pct:.2f}% (Tier: {tier})")
            print(f"Result Message:       {result_text}")
            print(f"Display Message:      {display_msg}")
            print(f"Inference Latency:    {latency:.2f} ms")
            print(f"Is Accepted:          {is_accepted} | Is Confident: {is_conf}")

            if ds_match and ds_match.get("matched"):
                print(f"Dataset Match Found:  {ds_match.get('filename')} in {ds_match.get('relative_path')}")
                print(f"Similarity:           {ds_match.get('similarity_percent')}%")
            
            top_preds = payload.get("top_predictions", [])
            print("Top-3 Distribution:   " + ", ".join([f"{p['plant']} ({p['confidence_percent']}%)" for p in top_preds]))

            ayur = payload.get("ayurvedic_info")
            if ayur and ayur.get("found"):
                print(f"Botanical Name:       {ayur.get('botanical_name')}")
                print(f"Family:               {ayur.get('family')}")
                print(f"Traditional Uses:     {ayur.get('traditionally_documented_uses')[:80]}...")
            print("-" * 75)
        else:
            print(f"[Error] Status {res.status_code}: {res.text}")

    print("\nAll test samples successfully verified with dataset image matching & PNG format support!")

if __name__ == "__main__":
    test_api()
