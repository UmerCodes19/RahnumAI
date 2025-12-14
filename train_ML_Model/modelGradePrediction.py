"""Train RandomForest grade predictor on the student dataset."""

from pathlib import Path
from typing import List

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

ALL_COLUMNS: List[str] = [
	"school",
	"sex",
	"age",
	"address",
	"famsize",
	"Pstatus",
	"Medu",
	"Fedu",
	"Mjob",
	"Fjob",
	"reason",
	"guardian",
	"traveltime",
	"studytime",
	"failures",
	"schoolsup",
	"famsup",
	"paid",
	"activities",
	"nursery",
	"higher",
	"internet",
	"romantic",
	"famrel",
	"freetime",
	"goout",
	"Dalc",
	"Walc",
	"health",
	"absences",
	"G1",
	"G2",
	"G3",
]
TARGET_COLUMN = "G3"
FEATURE_COLUMNS = [col for col in ALL_COLUMNS if col != TARGET_COLUMN]

CATEGORICAL_COLUMNS = [
	"school",
	"sex",
	"address",
	"famsize",
	"Pstatus",
	"Mjob",
	"Fjob",
	"reason",
	"guardian",
	"schoolsup",
	"famsup",
	"paid",
	"activities",
	"nursery",
	"higher",
	"internet",
	"romantic",
]
NUMERIC_COLUMNS = [col for col in FEATURE_COLUMNS if col not in CATEGORICAL_COLUMNS]

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "student-GradePrediction.csv"
MODEL_DIR = BASE_DIR / "models"
MODEL_PATH = MODEL_DIR / "student_grade_rf.joblib"


def build_pipeline() -> Pipeline:
	categorical_pipeline = Pipeline(
		steps=[
			("impute", SimpleImputer(strategy="most_frequent")),
			("onehot", OneHotEncoder(handle_unknown="ignore")),
		]
	)

	numeric_pipeline = Pipeline(
		steps=[
			("impute", SimpleImputer(strategy="median")),
		]
	)

	preprocessor = ColumnTransformer(
		transformers=[
			("cat", categorical_pipeline, CATEGORICAL_COLUMNS),
			("num", numeric_pipeline, NUMERIC_COLUMNS),
		]
	)

	model = RandomForestRegressor(
		n_estimators=300,
		random_state=42,
		max_depth=None,
		n_jobs=-1,
	)

	return Pipeline(steps=[("preprocess", preprocessor), ("model", model)])


def train_model() -> Pipeline:
	if not DATA_PATH.exists():
		raise FileNotFoundError(f"Dataset not found at {DATA_PATH}")

	df = pd.read_csv(DATA_PATH)
	missing = [col for col in ALL_COLUMNS if col not in df.columns]
	if missing:
		raise ValueError(f"Dataset missing expected columns: {missing}")

	X = df[FEATURE_COLUMNS]
	y = df[TARGET_COLUMN]

	X_train, X_test, y_train, y_test = train_test_split(
		X,
		y,
		test_size=0.2,
		random_state=42,
	)

	pipeline = build_pipeline()
	pipeline.fit(X_train, y_train)

	preds = pipeline.predict(X_test)
	mae = mean_absolute_error(y_test, preds)
	r2 = r2_score(y_test, preds)
	print(f"Hold-out MAE: {mae:.3f}")
	print(f"Hold-out R^2: {r2:.3f}")

	MODEL_DIR.mkdir(exist_ok=True)
	joblib.dump(pipeline, MODEL_PATH)
	print(f"Saved grade prediction pipeline -> {MODEL_PATH}")

	return pipeline


if __name__ == "__main__":
	train_model()