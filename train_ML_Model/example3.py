"""Demonstrate the trained TF-IDF similarity model on a sentence pair."""

from modelPlagiarismDetection import ensure_model, load_metrics, predict_similarity


def main():
    model = ensure_model()
    sentence_a = "Time management strategies often lower exam anxiety for students."
    sentence_b = "Breaking study tasks into smaller goals can help reduce academic stress."

    result = predict_similarity(sentence_a, sentence_b, model=model)
    print("Sentence A:", sentence_a)
    print("Sentence B:", sentence_b)
    print(f"Predicted similarity score (0-5): {result['score']:.3f}")
    print(f"Normalized similarity (0-1): {result['similarity']:.3f}")
    print(f"Cosine similarity: {result['cosine']:.3f}")

    metrics = load_metrics()
    if metrics:
        print(
            "\nValidation -> MAE: {val_mae:.3f}, RMSE: {val_rmse:.3f}, Pearson: {val_pearson:.3f}".format(
                **metrics
            )
        )


if __name__ == "__main__":
    main()
