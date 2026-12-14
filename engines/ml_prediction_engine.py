
from pathlib import Path

import joblib
import pandas as pd


MODEL_PATH = (
    Path(__file__).resolve().parent.parent
    / "ml"
    / "failure_model.pkl"
)

FEATURES = [
    "budget_adequacy",
    "market_validation",
    "technical_readiness",
    "team_experience",
    "resource_availability",
    "competition_intensity",
    "regulatory_complexity"
]

RISK_LEVELS = ["Low", "Medium", "High"]

_model_artifact = None


def load_failure_model():
    """Load the trained Random Forest model."""

    global _model_artifact

    if _model_artifact is None:
        if not MODEL_PATH.exists():
            raise FileNotFoundError(
                f"Trained model not found: {MODEL_PATH}"
            )

        _model_artifact = joblib.load(MODEL_PATH)

        if not isinstance(_model_artifact, dict):
            raise ValueError("Invalid model artifact format.")

        if "model" not in _model_artifact:
            raise ValueError("Model artifact is missing the model.")

        if _model_artifact.get("features") != FEATURES:
            raise ValueError(
                "Model feature configuration does not match "
                "the prediction engine."
            )

        if _model_artifact.get("label_source") != "synthetic_rule_based":
            raise ValueError("Unexpected model label source.")

    return _model_artifact


def validate_assessment_inputs(inputs):
    """Validate all seven assessment ratings."""

    if not isinstance(inputs, dict):
        raise ValueError("Assessment inputs must be a dictionary.")

    validated = {}

    for feature in FEATURES:
        value = inputs.get(feature)

        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(
                f"{feature} must be an integer between 1 and 5."
            )

        if not 1 <= value <= 5:
            raise ValueError(
                f"{feature} must be between 1 and 5."
            )

        validated[feature] = value

    return validated


def predict_failure_risk(inputs):
    """
    Predict the overall project risk category using
    the trained Random Forest classifier.

    The returned class probabilities represent model
    confidence for synthetic rule-derived labels.
    They are not real-world failure probabilities.
    """

    validated_inputs = validate_assessment_inputs(inputs)

    artifact = load_failure_model()
    model = artifact["model"]

    input_df = pd.DataFrame(
        [[validated_inputs[feature] for feature in FEATURES]],
        columns=FEATURES
    )

    predicted_level = model.predict(input_df)[0]

    probabilities = model.predict_proba(input_df)[0]

    class_probabilities = {
        str(label): round(float(probability) * 100, 2)
        for label, probability in zip(
            model.classes_,
            probabilities
        )
    }

    if predicted_level not in RISK_LEVELS:
        raise ValueError("Model returned an unknown risk category.")

    confidence = class_probabilities[predicted_level]

    return {
        "predicted_risk_level": predicted_level,
        "model_confidence": confidence,
        "class_probabilities": class_probabilities,
        "model_type": "Random Forest",
        "label_source": "synthetic_rule_based",
        "interpretation": (
            "This is a demonstration prediction trained on "
            "synthetic rule-generated labels. It does not "
            "represent a validated probability of actual "
            "project failure."
        )
    }
