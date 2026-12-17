
import sys
from pathlib import Path

# Add the project root to Python's import path.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from engines.ml_prediction_engine import predict_failure_risk


sample_inputs = {
    "budget_adequacy": 3,
    "market_validation": 4,
    "technical_readiness": 4,
    "team_experience": 3,
    "resource_availability": 3,
    "competition_intensity": 3,
    "regulatory_complexity": 2
}


if __name__ == "__main__":
    result = predict_failure_risk(sample_inputs)

    print("\nML Failure Prediction Result")
    print("----------------------------")

    for key, value in result.items():
        print(f"{key}: {value}")
