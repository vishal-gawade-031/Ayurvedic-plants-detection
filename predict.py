import sys
import argparse
from pathlib import Path

# Ensure root directory is in python path
ROOT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT_DIR))

from src.predictor import get_predictor
from src import config

def main():
    parser = argparse.ArgumentParser(description="AyurLeaf - Medicinal Plant Identification CLI")
    parser.add_argument("image_path", help="Path to the plant/leaf image file to identify")
    parser.add_argument("--threshold", type=float, default=config.CONFIDENCE_THRESHOLD, help=f"Confidence threshold (default: {config.CONFIDENCE_THRESHOLD})")
    args = parser.parse_args()

    image_path = Path(args.image_path)
    if not image_path.exists():
        print(f"Error: Specified image file does not exist: {image_path}")
        sys.exit(1)

    print("=" * 65)
    print("AYURLEAF – MEDICINAL PLANT IDENTIFICATION SYSTEM")
    print("=" * 65)

    # Loads model once through cached singleton
    predictor = get_predictor()

    print(f"\nAnalyzing: {image_path.name}...")
    result = predictor.predict(image_path, confidence_threshold=args.threshold)

    if not result.get("success"):
        print(f"\n[Error] {result.get('error', 'Unable to process image.')}")
        sys.exit(1)

    print(f"\nResult:          {result.get('result_text')}")
    print(f"Message:         {result.get('display_message')}")
    
    if result.get("is_accepted"):
        print(f"Confidence:      {result['confidence_percent']:.2f}% ({result.get('confidence_tier').capitalize()} confidence)")
        print(f"Input Format:    {result.get('image_format', 'PNG')}")
        print(f"Inference Time:  {result['inference_time_ms']:.2f} ms")
        
        match_info = result.get("dataset_match")
        if match_info and match_info.get("matched"):
            print(f"Dataset Match:   Found in database! File: {match_info.get('filename')} ({match_info.get('relative_path')})")
            print(f"Similarity:      {match_info.get('similarity_percent')}%")
        
        info = result.get("ayurvedic_info")
        if info and info.get("found"):
            print("\n" + "-" * 65)
            print("CURATED AYURVEDIC MEDICINAL PROFILE:")
            print("-" * 65)
            print(f"Botanical Name:       {info.get('botanical_name')}")
            print(f"Common Names:         {info.get('common_names')}")
            print(f"Family:               {info.get('family')}")
            print(f"Medicinal Parts:      {info.get('plant_parts')}")
            print(f"Traditional Uses:     {info.get('traditionally_documented_uses')}")
            print(f"Preparation:          {info.get('traditional_preparation')}")
            print(f"Precautions:          {info.get('precautions')}")
            print(f"Classical References: {info.get('reference_sources')}")
            print("-" * 65)
            print(f"DISCLAIMER: {info.get('disclaimer')}")
    else:
        print(f"Diagnostic Conf: {result['confidence_percent']:.2f}% (Separated metric; below 40% threshold)")
        print(f"Status:          No plant details shown for unaccepted / low-confidence image.")

    print("\nSupported Classes:")
    print(f"{len(predictor.classes)} plant classes: " + ", ".join(predictor.classes))
    print("=" * 65)

if __name__ == "__main__":
    main()
