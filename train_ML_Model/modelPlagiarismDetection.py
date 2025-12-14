"""Train a TF-IDF similarity regressor on the STS-B dataset."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Tuple

import joblib
import numpy as np

try:  # Optional training-time dependency
	import pandas as pd
except Exception:  # pragma: no cover - falls back when pandas missing
	pd = None

try:  # Optional training-time dependency
	from datasets import load_dataset
except Exception:  # pragma: no cover
	load_dataset = None

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error

BASE_DIR = Path(__file__).resolve().parent
MODEL_DIR = BASE_DIR / "models"
MODEL_DIR.mkdir(exist_ok=True)
MODEL_PATH = MODEL_DIR / "plagiarism_similarity_model.joblib"

DATASET_NAME = "sentence-transformers/stsb"
TRAIN_SPLIT = "train"
VAL_SPLIT = "validation"


def _ensure_training_dependencies() -> None:
	nmissing = []
	if pd is None:
		nmissing.append("pandas")
	if load_dataset is None:
		nmissing.append("datasets")
	if nmissing:
		raise ImportError(
			"Training the plagiarism similarity model requires the following packages: "
			+ ", ".join(nmissing)
		)


def cosine_single(vec_a, vec_b) -> float:
	numerator = vec_a.multiply(vec_b).sum()
	denominator = np.sqrt(vec_a.multiply(vec_a).sum()) * np.sqrt(vec_b.multiply(vec_b).sum())
	if denominator == 0:
		return 0.0
	return float(numerator / denominator)


def cosine_array(mat_a, mat_b) -> np.ndarray:
	numerators = mat_a.multiply(mat_b).sum(axis=1).A1
	norms_a = np.sqrt(mat_a.multiply(mat_a).sum(axis=1)).A1
	norms_b = np.sqrt(mat_b.multiply(mat_b).sum(axis=1)).A1
	denominators = norms_a * norms_b
	denominators[denominators == 0] = 1e-12
	return numerators / denominators


@dataclass
class SimilarityModel:
	vectorizer: TfidfVectorizer
	regressor: LinearRegression

	def predict(self, sentence_a: str, sentence_b: str) -> Tuple[float, float]:
		vectors = self.vectorizer.transform([sentence_a, sentence_b])
		cosine = cosine_single(vectors[0], vectors[1])
		score = float(self.regressor.predict([[cosine]])[0])
		score = float(np.clip(score, 0.0, 5.0))
		return score, float(cosine)


SimilarityModel.__module__ = "modelPlagiarismDetection"



def load_stsb_dataframe(split: str) -> "pd.DataFrame":
	_ensure_training_dependencies()
	dataset = load_dataset(DATASET_NAME, split=split)
	df = dataset.to_pandas()
	return df[["sentence1", "sentence2", "score"]]


def fit_vectorizer(df: pd.DataFrame) -> TfidfVectorizer:
	if pd is None:
		raise ImportError("pandas is required to train the plagiarism similarity model")
	corpus = pd.concat([df["sentence1"], df["sentence2"]], ignore_index=True)
	vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=2)
	vectorizer.fit(corpus)
	return vectorizer



def train_model() -> Tuple[Dict[str, object], Dict[str, float]]:
	_ensure_training_dependencies()
	train_df = load_stsb_dataframe(TRAIN_SPLIT)
	vectorizer = fit_vectorizer(train_df)
	vec1 = vectorizer.transform(train_df["sentence1"])
	vec2 = vectorizer.transform(train_df["sentence2"])
	train_cos = cosine_array(vec1, vec2).reshape(-1, 1)
	y_train = train_df["score"].values
	regressor = LinearRegression()
	regressor.fit(train_cos, y_train)

	val_df = load_stsb_dataframe(VAL_SPLIT)
	val_cos = cosine_array(
		vectorizer.transform(val_df["sentence1"]),
		vectorizer.transform(val_df["sentence2"]),
	)
	val_pred = regressor.predict(val_cos.reshape(-1, 1))
	val_true = val_df["score"].values
	metrics = {
		"val_mae": float(mean_absolute_error(val_true, val_pred)),
		"val_rmse": float(np.sqrt(mean_squared_error(val_true, val_pred))),
		"val_pearson": float(np.corrcoef(val_true, val_pred)[0, 1]),
		"train_size": int(len(train_df)),
		"val_size": int(len(val_df)),
	}
	model_data = {"vectorizer": vectorizer, "regressor": regressor}
	return model_data, metrics


def save_artifact(model_data: Dict[str, object], metrics: Dict[str, float]) -> None:
	payload = {"model_data": model_data, "metrics": metrics}
	joblib.dump(payload, MODEL_PATH)
	print(f"Saved similarity model -> {MODEL_PATH}")
	print(
		"Validation metrics | MAE: {val_mae:.3f} | RMSE: {val_rmse:.3f} | Pearson: {val_pearson:.3f}".format(
			**metrics
		)
	)


def train_and_save() -> SimilarityModel:
	model_data, metrics = train_model()
	save_artifact(model_data, metrics)
	return SimilarityModel(**model_data)


def _load_artifact() -> Dict[str, object]:
	if not MODEL_PATH.exists():
		raise FileNotFoundError(
			f"Missing model at {MODEL_PATH}. Run modelPlagiarismDetection.py first."
		)
	return joblib.load(MODEL_PATH)


def load_model() -> SimilarityModel:
	artifact = _load_artifact()
	model_data = artifact["model_data"]
	return SimilarityModel(**model_data)


def load_metrics() -> Dict[str, float]:
	return _load_artifact().get("metrics", {})


def ensure_model() -> SimilarityModel:
	if MODEL_PATH.exists():
		return load_model()
	return train_and_save()


def predict_similarity(sentence_a: str, sentence_b: str, model: SimilarityModel | None = None) -> Dict[str, float]:
	model = model or load_model()
	score, cosine = model.predict(sentence_a, sentence_b)
	return {
		"score": score,
		"similarity": score / 5.0,
		"cosine": cosine,
	}


if __name__ == "__main__":
    train_and_save()


