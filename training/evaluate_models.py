import sys
import json
from pathlib import Path

# Add project root to path
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

import numpy as np
import torch
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score
from src import config
from training.common_train import get_dataloaders, create_model

def evaluate_model_file(model_path, model_name="MobileNetV2"):
    print("=" * 65)
    print(f"EVALUATING MODEL: {model_path.name}")
    print("=" * 65)

    if not model_path.exists():
        print(f"Error: Model not found at {model_path}")
        return

    _, _, test_loader, _, _, _ = get_dataloaders()
    model = create_model(model_name)
    state_dict = torch.load(str(model_path), map_location="cpu", weights_only=True)
    model.load_state_dict(state_dict)
    model.eval()

    all_preds = []
    all_targets = []
    with torch.no_grad():
        for inputs, labels in test_loader:
            outputs = model(inputs)
            _, preds = torch.max(outputs, 1)
            all_preds.extend(preds.cpu().numpy())
            all_targets.extend(labels.numpy())

    y_test = np.array(all_targets)
    y_pred = np.array(all_preds)

    acc = accuracy_score(y_test, y_pred)
    print(f"\nOverall Test Accuracy: {acc * 100:.2f}%")

    print("\nDetailed Classification Report:")
    target_names = [config.CLASSES[i] for i in range(config.NUM_CLASSES)]
    report = classification_report(
        y_test, y_pred,
        target_names=target_names,
        zero_division=0
    )
    print(report)

if __name__ == "__main__":
    target = config.MODELS_DIR / "best_model.pt"
    m_name = "MobileNetV2"
    if len(sys.argv) > 1:
        target = Path(sys.argv[1])
    if len(sys.argv) > 2:
        m_name = sys.argv[2]
    evaluate_model_file(target, m_name)
