
import csv
import random
from pathlib import Path

random.seed(42)

OUTPUT_FILE = Path(__file__).parent / "dataset.csv"
NUM_RECORDS = 10000

FEATURES = [
    "budget_adequacy",
    "market_validation",
    "technical_readiness",
    "team_experience",
    "resource_availability",
    "competition_intensity",
    "regulatory_complexity"
]


def calculate_risk_score(ratings):
    financial = (6 - ratings["budget_adequacy"]) / 5 * 100

    market = (6 - ratings["market_validation"]) / 5 * 100

    technical = (6 - ratings["technical_readiness"]) / 5 * 100

    operational = (
        (6 - ratings["team_experience"])
        + (6 - ratings["resource_availability"])
    ) / 10 * 100

    competition_regulatory = (
        ratings["competition_intensity"]
        + ratings["regulatory_complexity"] - 2
    ) / 8 * 100

    overall = (
        financial * 0.20
        + market * 0.25
        + technical * 0.20
        + operational * 0.20
        + competition_regulatory * 0.15
    )

    return round(overall, 2)


def classify_risk(score):
    if score < 35:
        return "Low"
    elif score < 65:
        return "Medium"
    return "High"


def generate_dataset():
    records = []

    for _ in range(NUM_RECORDS):
        ratings = {
            feature: random.randint(1, 5)
            for feature in FEATURES
        }

        risk_score = calculate_risk_score(ratings)
        risk_level = classify_risk(risk_score)

        records.append({
            **ratings,
            "overall_risk_score": risk_score,
            "risk_level": risk_level
        })

    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=FEATURES + [
                "overall_risk_score",
                "risk_level"
            ]
        )

        writer.writeheader()
        writer.writerows(records)

    print(f"Dataset generated: {OUTPUT_FILE}")
    print(f"Total records: {len(records)}")

    counts = {}
    for record in records:
        label = record["risk_level"]
        counts[label] = counts.get(label, 0) + 1

    print("\nRisk-level distribution:")
    for level in ["Low", "Medium", "High"]:
        print(f"{level}: {counts.get(level, 0)}")


if __name__ == "__main__":
    generate_dataset()
