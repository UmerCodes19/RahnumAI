"""Example script to run inference with the trained stress-level model."""

from pathlib import Path

import joblib
import pandas as pd

from modelStressLevel import FEATURE_COLUMNS, MODEL_PATH, build_text_corpus


def load_model(model_path: Path):
    if not model_path.exists():
        raise FileNotFoundError(
            f"Could not find trained model at {model_path}. Run modelStressLevel.py first."
        )
    return joblib.load(model_path)


def predict_sample(sample: dict) -> None:
    missing = [col for col in FEATURE_COLUMNS if col not in sample]
    if missing:
        raise ValueError(f"Sample missing required features: {missing}")

    df = pd.DataFrame([sample])
    corpus = build_text_corpus(df)
    model = load_model(MODEL_PATH)

    pred = model.predict(corpus)[0]
    proba = model.predict_proba(corpus)[0]
    label_scores = dict(zip(model.classes_, proba))

    print("Input sample:")
    for key, value in sample.items():
        print(f"  {key}: {value}")

    print(f"\nPredicted stress level: {pred}")
    print("Class probabilities:")
    for cls, score in label_scores.items():
        print(f"  {cls}: {score:.3f}")


def main():
    demo_sample = {
        "anxiety_level": 7,
        "self_esteem": 3,
        "mental_health_history": 1,
        "depression": 6,
        "headache": 5,
        "blood_pressure": 2,
        "sleep_quality": 4,
        "breathing_problem": 3,
        "noise_level": 6,
        "living_conditions": 5,
        "safety": 7,
        "basic_needs": 6,
        "academic_performance": 7,
        "study_load": 8,
        "teacher_student_relationship": 5,
        "future_career_concerns": 8,
        "social_support": 4,
        "peer_pressure": 6,
        "extracurricular_activities": 3,
        "bullying": 2,
    }

    predict_sample(demo_sample)


if __name__ == "__main__":
    main()
