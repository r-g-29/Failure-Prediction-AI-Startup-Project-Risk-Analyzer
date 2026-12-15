
import json
from pathlib import Path

import joblib
import pandas as pd

from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix
)


BASE_DIR = Path(__file__).parent

DATASET_FILE = BASE_DIR / "dataset.csv"
MODEL_FILE = BASE_DIR / "failure_model.pkl"
METRICS_FILE = BASE_DIR / "training_metrics.json"

FEATURES = [
    "budget_adequacy",
    "market_validation",
    "technical_readiness",
    "team_experience",
    "resource_availability",
    "competition_intensity",
    "regulatory_complexity"
]

TARGET = "risk_level"


def train_model():
    if not DATASET_FILE.exists():
        raise FileNotFoundError(
            "Dataset not found. Run generate_dataset.py first."
        )

    df = pd.read_csv(DATASET_FILE)

    if df.empty:
        raise ValueError("The dataset is empty.")

    if df[FEATURES + [TARGET]].isnull().any().any():
        raise ValueError("Dataset contains missing values.")

    X = df[FEATURES]
    y = df[TARGET]

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.20,
        random_state=42,
        stratify=y
    )

    model = RandomForestClassifier(
        n_estimators=300,
        max_depth=None,
        min_samples_split=2,
        min_samples_leaf=2,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1
    )

    model.fit(X_train, y_train)

    predictions = model.predict(X_test)

    accuracy = accuracy_score(y_test, predictions)

    report = classification_report(
        y_test,
        predictions,
        labels=["Low", "Medium", "High"],
        output_dict=True,
        zero_division=0
    )

    matrix = confusion_matrix(
        y_test,
        predictions,
        labels=["Low", "Medium", "High"]
    )

    model_artifact = {
        "model": model,
        "features": FEATURES,
        "classes": ["Low", "Medium", "High"],
        "label_source": "synthetic_rule_based",
        "risk_thresholds": {
            "low": 35,
            "medium": 65
        }
    }

    joblib.dump(model_artifact, MODEL_FILE)

    metrics = {
        "dataset_size": len(df),
        "training_records": len(X_train),
        "testing_records": len(X_test),
        "accuracy": round(float(accuracy), 4),
        "classification_report": report,
        "confusion_matrix": matrix.tolist(),
        "class_order": ["Low", "Medium", "High"],
        "feature_importance": {
            feature: round(float(importance), 4)
            for feature, importance in zip(
                FEATURES,
                model.feature_importances_
            )
        },
        "model_type": "Random Forest",
        "label_source": "synthetic_rule_based"
    }

    with open(METRICS_FILE, "w", encoding="utf-8") as file:
        json.dump(metrics, file, indent=4)

    print("\nModel training completed.")
    print(f"Accuracy: {accuracy:.4f}")

    print("\nClassification Report:")
    print(classification_report(
        y_test,
        predictions,
        labels=["Low", "Medium", "High"],
        zero_division=0
    ))

    print("\nConfusion Matrix:")
    print(matrix)

    print(f"\nModel saved: {MODEL_FILE}")
    print(f"Metrics saved: {METRICS_FILE}")


if __name__ == "__main__":
    train_model()
