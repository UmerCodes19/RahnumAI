"""Train a stress-level classifier using MultinomialNB + TF-IDF."""

from pathlib import Path
from typing import Iterable

import joblib
import pandas as pd
from sklearn.metrics import classification_report
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer

FEATURE_COLUMNS = [
	"anxiety_level",
	"self_esteem",
	"mental_health_history",
	"depression",
	"headache",
	"blood_pressure",
	"sleep_quality",
	"breathing_problem",
	"noise_level",
	"living_conditions",
	"safety",
	"basic_needs",
	"academic_performance",
	"study_load",
	"teacher_student_relationship",
	"future_career_concerns",
	"social_support",
	"peer_pressure",
	"extracurricular_activities",
	"bullying",
]
TARGET_COLUMN = "stress_level"
RANDOM_STATE = 42

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "StressLevelDataset.csv"
MODEL_DIR = BASE_DIR / "models"
MODEL_PATH = MODEL_DIR / "stress_level_nb_pipeline.joblib"


def _row_to_text(row: pd.Series, columns: Iterable[str]) -> str:
	"""Turn heterogenous feature values into a simple token string."""
	tokens = []
	for col in columns:
		val = str(row[col]).strip().replace(" ", "_")
		tokens.append(f"{col}_{val}")
	return " ".join(tokens)


def build_text_corpus(df: pd.DataFrame) -> pd.Series:
	df = df.copy()
	df[FEATURE_COLUMNS] = df[FEATURE_COLUMNS].fillna("unknown").astype(str)
	return df.apply(lambda row: _row_to_text(row, FEATURE_COLUMNS), axis=1)


def train_model() -> Pipeline:
	if not DATA_PATH.exists():
		raise FileNotFoundError(f"Dataset not found at {DATA_PATH}")

	df = pd.read_csv(DATA_PATH)
	missing = [col for col in FEATURE_COLUMNS + [TARGET_COLUMN] if col not in df.columns]
	if missing:
		raise ValueError(f"Dataset missing columns: {missing}")

	X_text = build_text_corpus(df)
	y = df[TARGET_COLUMN].astype(str)

	stratify = y if y.nunique() > 1 else None
	X_train, X_test, y_train, y_test = train_test_split(
		X_text,
		y,
		test_size=0.2,
		random_state=RANDOM_STATE,
		stratify=stratify,
	)

	pipeline = Pipeline(
		steps=[
			("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=1)),
			("nb", MultinomialNB()),
		]
	)

	pipeline.fit(X_train, y_train)
	y_pred = pipeline.predict(X_test)
	print("Model evaluation on hold-out set:")
	print(classification_report(y_test, y_pred))

	MODEL_DIR.mkdir(exist_ok=True)
	joblib.dump(pipeline, MODEL_PATH)
	print(f"Saved stress-level pipeline -> {MODEL_PATH}")

	return pipeline


if __name__ == "__main__":
	train_model()
