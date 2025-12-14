"""Example usage of the RandomForest grade prediction pipeline."""

from pathlib import Path

import joblib
import pandas as pd

from modelGradePrediction import FEATURE_COLUMNS, MODEL_PATH


def load_model(model_path: Path):
    if not model_path.exists():
        raise FileNotFoundError(
            f"Model not found at {model_path}. Run modelGradePrediction.py first."
        )
    return joblib.load(model_path)


def predict_grade(sample: dict) -> None:
    missing = [col for col in FEATURE_COLUMNS if col not in sample]
    if missing:
        raise ValueError(f"Sample missing required keys: {missing}")

    df = pd.DataFrame([sample])
    model = load_model(MODEL_PATH)

    pred = model.predict(df)[0]
    print("Input features:")
    for key, value in sample.items():
        print(f"  {key}: {value}")

    print(f"\nPredicted final grade (G3): {pred:.2f}")


def main():
    demo_sample = {
        "school": "GP",
        "sex": "F",
        "age": 16,
        "address": "U",
        "famsize": "GT3",
        "Pstatus": "T",
        "Medu": 3,
        "Fedu": 2,
        "Mjob": "services",
        "Fjob": "health",
        "reason": "course",
        "guardian": "mother",
        "traveltime": 1,
        "studytime": 2,
        "failures": 0,
        "schoolsup": "no",
        "famsup": "yes",
        "paid": "no",
        "activities": "yes",
        "nursery": "yes",
        "higher": "yes",
        "internet": "yes",
        "romantic": "no",
        "famrel": 4,
        "freetime": 3,
        "goout": 2,
        "Dalc": 1,
        "Walc": 1,
        "health": 4,
        "absences": 4,
        "G1": 14,
        "G2": 15,
    }

    predict_grade(demo_sample)


if __name__ == "__main__":
    main()
