"""Accuracy, precision, recall, F1 and confusion matrices, in plain Python."""
from __future__ import annotations


def classification_report(gold: list[str], predicted: list[str]) -> dict:
    if len(gold) != len(predicted) or not gold:
        raise ValueError("gold and predicted must be non-empty and the same length")
    labels = sorted(set(gold) | set(predicted))
    matrix = [[0] * len(labels) for _ in labels]
    index = {label: i for i, label in enumerate(labels)}
    for g, p in zip(gold, predicted):
        matrix[index[g]][index[p]] += 1
    per_class = {}
    for i, label in enumerate(labels):
        hit = matrix[i][i]
        support = sum(matrix[i])
        guessed = sum(row[i] for row in matrix)
        precision = hit / guessed if guessed else 0.0
        recall = hit / support if support else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        per_class[label] = {"precision": precision, "recall": recall, "f1": f1, "support": support}
    present = [per_class[label] for label in labels if per_class[label]["support"]]
    return {
        "accuracy": sum(matrix[i][i] for i in range(len(labels))) / len(gold),
        "macro_precision": sum(c["precision"] for c in present) / len(present),
        "macro_recall": sum(c["recall"] for c in present) / len(present),
        "macro_f1": sum(c["f1"] for c in present) / len(present),
        "labels": labels,
        "per_class": per_class,
        "confusion_matrix": matrix,
    }
