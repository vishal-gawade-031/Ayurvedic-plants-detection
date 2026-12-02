import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from training.common_train import train_model

def main():
    metrics = train_model(model_name="MobileNetV2", epochs_p1=25, epochs_p2=15)
    print("\nTraining & Evaluation Complete for MobileNetV2:")
    print(f"Test Accuracy:       {metrics['test_accuracy'] * 100:.2f}%")
    print(f"Macro F1 Score:      {metrics['macro_f1']:.4f}")
    print(f"Model File Size:     {metrics['file_size_mb']} MB")
    print(f"CPU Inference Speed: {metrics['cpu_inference_time_ms']} ms")
    if metrics["overfitting_detected"]:
        print(f"Note: {metrics['overfitting_note']}")

if __name__ == "__main__":
    main()
