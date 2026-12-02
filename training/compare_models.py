import os
import sys
import json
import shutil
import csv
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import ConfusionMatrixDisplay
from src import config

MODEL_NAMES = ["MobileNetV2", "MobileNetV3", "EfficientNetB0", "ResNet50"]

def load_metrics():
    metrics_list = []
    for name in MODEL_NAMES:
        path = config.REPORTS_DIR / f"metrics_{name.lower()}.json"
        if path.exists():
            with open(path, "r") as f:
                data = json.load(f)
                metrics_list.append(data)
        else:
            print(f"Warning: Metrics file not found for {name} ({path})")
    return metrics_list

def select_best_model(metrics_list):
    """
    Selects best model balancing accuracy, macro F1, model size, and CPU latency.
    Lightweight models (MobileNet) are preferred over heavier ones if performance is comparable.
    Score = (Macro F1 * 0.40) + (Test Acc * 0.30) + (Speed Bonus * 0.20) + (Size Bonus * 0.10)
    """
    if not metrics_list:
        raise ValueError("No model metrics available to compare.")

    best_model = None
    highest_score = -1.0

    min_latency = min(m["cpu_inference_time_ms"] for m in metrics_list)
    min_size = min(m["file_size_mb"] for m in metrics_list)

    for m in metrics_list:
        # Normalized scores between 0 and 1
        speed_score = min_latency / max(m["cpu_inference_time_ms"], 1e-5)
        size_score = min_size / max(m["file_size_mb"], 1e-5)
        f1_score = m["macro_f1"]
        acc_score = m["test_accuracy"]

        # Composite score
        total_score = (f1_score * 0.40) + (acc_score * 0.30) + (speed_score * 0.20) + (size_score * 0.10)
        m["composite_score"] = round(total_score, 4)

        if total_score > highest_score:
            highest_score = total_score
            best_model = m

    return best_model

def generate_comparison_csv(metrics_list):
    csv_path = config.REPORTS_DIR / "model_comparison.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "Model Name", "Train Accuracy", "Val Accuracy", "Test Accuracy",
            "Macro F1", "Macro Precision", "Macro Recall", "Parameters",
            "Model Size (MB)", "CPU Latency (ms)", "CPU Latency (s)",
            "Training Duration (s)", "Overfitting Detected", "Overfitting Note"
        ])
        for m in metrics_list:
            writer.writerow([
                m["model_name"],
                m["train_accuracy"],
                m["val_accuracy"],
                m["test_accuracy"],
                m["macro_f1"],
                m["macro_precision"],
                m["macro_recall"],
                m["total_params"],
                m["file_size_mb"],
                m["cpu_inference_time_ms"],
                m["cpu_inference_time_sec"],
                m["training_duration_sec"],
                m["overfitting_detected"],
                m["overfitting_note"]
            ])
    print(f"Comparison CSV saved to: {csv_path}")

def plot_confusion_matrix(best_model_metrics):
    cm = np.array(best_model_metrics["confusion_matrix"])
    fig, ax = plt.subplots(figsize=(16, 14))
    disp = ConfusionMatrixDisplay(confusion_matrix=cm, display_labels=config.CLASSES)
    disp.plot(cmap="Blues", ax=ax, xticks_rotation=45, colorbar=True)
    plt.title(f"Confusion Matrix - Best Model: {best_model_metrics['model_name']} (Test Set)", fontsize=14, fontweight="bold", pad=15)
    plt.xlabel("Predicted Plant Class", fontsize=12)
    plt.ylabel("Ground Truth Plant Class", fontsize=12)
    plt.xticks(rotation=45, ha="right", fontsize=9)
    plt.yticks(rotation=0, fontsize=9)
    plt.tight_layout()
    out_path = config.REPORTS_DIR / "confusion_matrix.png"
    plt.savefig(out_path, dpi=150)
    plt.close()
    print(f"Confusion matrix plot saved to: {out_path}")

def generate_evaluation_report(metrics_list, best_model):
    report_path = config.REPORTS_DIR / "evaluation_report.txt"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("=" * 80 + "\n")
        f.write("AYURLEAF – MODEL COMPARISON & COMPREHENSIVE EVALUATION REPORT\n")
        f.write("=" * 80 + "\n\n")
        f.write("DATASET CONSTRAINTS & EVALUATION SETUP:\n")
        f.write(f"- Number of classes: {config.NUM_CLASSES}\n")
        f.write(f"- Original images per class: 4 (Total: 96 original images)\n")
        f.write("- Data split: 2 train (48 total) / 1 validation (24 total) / 1 test (24 total)\n")
        f.write("- Augmentation: Dynamic on-the-fly augmentation applied strictly during training;\n")
        f.write("  NO augmentation applied to validation or test images.\n")
        f.write("- IMPORTANT: Due to tiny sample size, high training accuracy must not be claimed\n")
        f.write("  as production real-world accuracy.\n\n")
        f.write("MODEL COMPARISON TABLE:\n")
        f.write("-" * 95 + "\n")
        f.write(f"{'Model':<15} | {'Acc (Test)':<10} | {'Macro F1':<10} | {'Params':<12} | {'Size (MB)':<10} | {'CPU Time':<12} | {'Score':<8}\n")
        f.write("-" * 95 + "\n")
        for m in metrics_list:
            f.write(f"{m['model_name']:<15} | {m['test_accuracy']*100:<9.2f}% | {m['macro_f1']:<10.4f} | {m['total_params']:<12,d} | {m['file_size_mb']:<10.2f} | {m['cpu_inference_time_ms']:<7.2f} ms | {m.get('composite_score', 0):<8.4f}\n")
        f.write("-" * 95 + "\n\n")

        f.write(f"SELECTED BEST MODEL: {best_model['model_name']}\n")
        f.write(f"- Test Accuracy: {best_model['test_accuracy']*100:.2f}%\n")
        f.write(f"- Macro F1 Score: {best_model['macro_f1']:.4f}\n")
        f.write(f"- Model File Size: {best_model['file_size_mb']} MB\n")
        f.write(f"- Average CPU Inference Latency: {best_model['cpu_inference_time_ms']} ms ({best_model['cpu_inference_time_sec']} s)\n")
        f.write(f"- Overfitting Assessment: {best_model['overfitting_note']}\n\n")

        f.write("RATIONALE:\n")
        f.write(f"The model {best_model['model_name']} was selected because it delivers the optimal\n")
        f.write("compromise between validation/test discriminative power, low parameter count, small memory\n")
        f.write("footprint, and rapid CPU execution for seamless Flask web deployment.\n")
    print(f"Evaluation report saved to: {report_path}")

def main():
    print("=" * 60)
    print("Comparing Models and Selecting the Optimal Deployment Model")
    print("=" * 60)

    metrics_list = load_metrics()
    if not metrics_list:
        print("Error: No model metrics found. Please train models first.")
        sys.exit(1)

    best_model = select_best_model(metrics_list)
    print(f"\nOptimal Model Selected: {best_model['model_name']}")

    # 1. Copy best model to models/best_model.pt
    source_model = config.MODELS_DIR / f"{best_model['model_name'].lower()}.pt"
    dest_model = config.MODELS_DIR / "best_model.pt"
    if source_model.exists():
        shutil.copyfile(source_model, dest_model)
        print(f"Saved best model artifact to: {dest_model}")

    # 2. Save model metadata
    metadata = {
        "model_name": best_model["model_name"],
        "num_classes": config.NUM_CLASSES,
        "input_size": str(config.IMG_SIZE),
        "confidence_threshold": config.CONFIDENCE_THRESHOLD,
        "classes": config.CLASSES,
        "training_images": len(config.CLASSES) * 2,
        "validation_images": len(config.CLASSES) * 1,
        "test_images": len(config.CLASSES) * 1,
        "total_original_images": len(config.CLASSES) * 4,
        "test_accuracy": best_model["test_accuracy"],
        "macro_f1": best_model["macro_f1"],
        "cpu_inference_time_ms": best_model["cpu_inference_time_ms"],
        "model_file_size_mb": best_model["file_size_mb"],
        "overfitting_detected": best_model["overfitting_detected"],
        "notes": (
            "Transfer learning model trained on 24 medicinal plant classes. "
            "Includes confidence threshold rejection and out-of-distribution guardrails. "
            "Pretrained ImageNet feature extractor with fine-tuned top layers."
        )
    }
    metadata_path = config.MODELS_DIR / "model_metadata.json"
    with open(metadata_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)
    print(f"Saved model metadata to: {metadata_path}")

    # 3. Export comparison CSV
    generate_comparison_csv(metrics_list)

    # 4. Plot confusion matrix
    plot_confusion_matrix(best_model)

    # 5. Write comprehensive evaluation report
    generate_evaluation_report(metrics_list, best_model)

    # 6. Display Comparison Table in Console
    print("\n" + "=" * 95)
    print(f"{'Model':<15} | {'Test Acc':<10} | {'Macro F1':<10} | {'Params':<12} | {'Size (MB)':<10} | {'CPU Latency':<12} | {'Score':<8}")
    print("-" * 95)
    for m in metrics_list:
        print(f"{m['model_name']:<15} | {m['test_accuracy']*100:<9.2f}% | {m['macro_f1']:<10.4f} | {m['total_params']:<12,d} | {m['file_size_mb']:<10.2f} | {m['cpu_inference_time_ms']:<7.2f} ms | {m['composite_score']:<8.4f}")
    print("=" * 95)

if __name__ == "__main__":
    main()
