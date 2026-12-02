"""
Confidence-Based Result Evaluation Module for AyurLeaf Plant Identification.

Implements strict four-tier confidence gating rules:
- Range 1 [80% - 100%]: "Identified plant: <Plant>" (High confidence)
- Range 2 [50% - <80%]: "Predicted plant: <Plant> (lower confidence)" (Moderate confidence)
- Range 3 [40% - <50%]: "Looks like <Plant>, but confidence is low." (Low confidence)
- Range 4 [<40%]:        "Please provide a clear image as input." (Rejected / Unclear)

Safety note:
Confidence scores above 40% do not guarantee that the image contains a plant.
Results below 40% reject plant identification and omit plant details to prevent
misleading users.
"""

from typing import Dict, Any, Optional
import math


def evaluate_confidence(
    predicted_plant: Optional[str],
    confidence_score: float,
    is_percentage: Optional[bool] = None
) -> Dict[str, Any]:
    """
    Evaluates confidence score against the 4 defined ranges and formats output strings.

    Args:
        predicted_plant: The plant name predicted by the model (e.g., 'Neem').
        confidence_score: The probability [0.0 - 1.0] or percentage [0.0 - 100.0].
        is_percentage: Explicit flag indicating whether confidence_score is already a percentage.
                       If None, automatically inferred (values <= 1.0 treated as probabilities).

    Returns:
        dict containing:
        - range_id: int (1, 2, 3, or 4)
        - tier: str ('high', 'moderate', 'low', 'unclear')
        - result_text: str (exact match for required test table)
        - display_message: str (formatted with confidence percentage)
        - status_badge: str
        - is_accepted: bool (True for ranges 1-3, False for range 4)
        - is_confident: bool (True for range 1, True for range 2 accepted candidate, False for ranges 3-4)
        - plant: Optional[str] (None if range 4 / rejected)
        - confidence_percent: float [0.0 - 100.0]
        - diagnostic: Optional[dict]
    """
    # 1. Validate confidence score
    if confidence_score is None or not isinstance(confidence_score, (int, float)) or math.isnan(confidence_score) or math.isinf(confidence_score):
        return {
            "range_id": 4,
            "tier": "unclear",
            "result_text": "Please provide a clear image as input.",
            "display_message": "Please provide a clear image as input.",
            "status_badge": "Invalid / Non-finite Prediction",
            "is_accepted": False,
            "is_confident": False,
            "plant": None,
            "confidence_percent": 0.0,
            "diagnostic": {
                "error": "Non-finite or invalid confidence score received.",
                "raw_candidate": predicted_plant
            }
        }

    # 2. Convert to percentage [0.0 - 100.0] without double multiplication
    if is_percentage is True:
        conf_pct = float(confidence_score)
    elif is_percentage is False:
        conf_pct = float(confidence_score) * 100.0
    else:
        # Auto-detect: if in [0.0, 1.0] and not 0.0 with explicit intent, convert to percentage
        # Edge case: exactly 1.0 is treated as 100.0% probability
        if 0.0 <= confidence_score <= 1.0:
            conf_pct = float(confidence_score) * 100.0
        else:
            conf_pct = float(confidence_score)

    conf_pct = round(conf_pct, 2)
    plant_name = predicted_plant or "Unknown Plant"

    # 3. Apply exact 4-tier rules and boundaries
    # Boundary rules:
    # 80% belongs to range 1
    # 50% belongs to range 2
    # 40% belongs to range 3
    # below 40% belongs to range 4

    if conf_pct >= 80.0:
        # Range 1: 80% to 100%
        return {
            "range_id": 1,
            "tier": "high",
            "result_text": f"Identified plant: {plant_name}",
            "display_message": f"Identified plant: {plant_name} ({conf_pct:.2f}% confidence)",
            "status_badge": "High Confidence",
            "is_accepted": True,
            "is_confident": True,
            "plant": plant_name,
            "confidence_percent": conf_pct,
            "diagnostic": None
        }

    elif conf_pct >= 50.0:
        # Range 2: 50% to below 80%
        return {
            "range_id": 2,
            "tier": "moderate",
            "result_text": f"Predicted plant: {plant_name} (lower confidence)",
            "display_message": f"Predicted plant: {plant_name} ({conf_pct:.2f}% confidence)",
            "status_badge": "Lower Confidence",
            "is_accepted": True,
            "is_confident": True,
            "plant": plant_name,
            "confidence_percent": conf_pct,
            "diagnostic": None
        }

    elif conf_pct >= 40.0:
        # Range 3: 40% to below 50%
        return {
            "range_id": 3,
            "tier": "low",
            "result_text": f"Looks like {plant_name}, but confidence is low.",
            "display_message": f"Looks like {plant_name}, but confidence is low. ({conf_pct:.2f}% confidence)",
            "status_badge": "Low Confidence",
            "is_accepted": True,
            "is_confident": False,
            "plant": plant_name,
            "confidence_percent": conf_pct,
            "diagnostic": None
        }

    else:
        # Range 4: Confidence below 40%
        # Do not display a plant name as an identified result.
        # Do not display misleading plant information or plant details.
        # Diagnostic confidence score is separated.
        return {
            "range_id": 4,
            "tier": "unclear",
            "result_text": "Please provide a clear image as input.",
            "display_message": "Please provide a clear image as input.",
            "status_badge": "Image Unclear",
            "is_accepted": False,
            "is_confident": False,
            "plant": None,
            "confidence_percent": conf_pct,
            "diagnostic": {
                "diagnostic_confidence_percent": conf_pct,
                "diagnostic_raw_candidate": plant_name,
                "diagnostic_threshold": 40.0,
                "status": "below_threshold"
            }
        }


def get_confidence_result_text(predicted_plant: str, confidence_score: float, is_percentage: Optional[bool] = None) -> str:
    """
    Returns the exact result text specified by the requirements table:
    - 80% - 100%: "Identified plant: <Plant>"
    - 50% - <80%: "Predicted plant: <Plant> (lower confidence)"
    - 40% - <50%: "Looks like <Plant>, but confidence is low."
    - <40%:       "Please provide a clear image as input."
    """
    res = evaluate_confidence(predicted_plant, confidence_score, is_percentage=is_percentage)
    return res["result_text"]


def get_confidence_display_message(predicted_plant: str, confidence_score: float, is_percentage: Optional[bool] = None) -> str:
    """
    Returns the user-facing display message including confidence percentage when accepted:
    - 80% - 100%: "Identified plant: <Plant> (<conf>% confidence)"
    - 50% - <80%: "Predicted plant: <Plant> (<conf>% confidence)"
    - 40% - <50%: "Looks like <Plant>, but confidence is low. (<conf>% confidence)"
    - <40%:       "Please provide a clear image as input."
    """
    res = evaluate_confidence(predicted_plant, confidence_score, is_percentage=is_percentage)
    return res["display_message"]
