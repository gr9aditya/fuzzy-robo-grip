"""Recompute report evidence without modifying the original evaluation outputs."""
from pathlib import Path
import csv
import hashlib
import importlib.metadata
import json
import platform
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "evaluation"))

import numpy as np
from sklearn.metrics import confusion_matrix
from sklearn.tree import DecisionTreeClassifier
from train_decision_tree import (
    MamdaniSlipDetector, best_f1_threshold, calculate_metrics,
    grouped_train_validation_test_split, load_experiments,
)
from survey_app import build_survey_cases, score_answers


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    base = ROOT / "evaluation"
    dataset = base / "data/slipDataset_SpoolSolder_tactile.h5"
    features, labels, groups = load_experiments([dataset])
    train, validation, test = grouped_train_validation_test_split(labels, groups, 42)
    assert not (set(groups[train]) & set(groups[validation]))
    assert not (set(groups[train]) & set(groups[test]))
    assert not (set(groups[validation]) & set(groups[test]))
    saved_metrics = {r["model"]: r for r in read_csv(base / "results/metrics.csv")}
    prediction_rows = read_csv(base / "results/test_predictions.csv")
    assert len(prediction_rows) == len(test)
    assert np.array_equal([int(r["true_slip"]) for r in prediction_rows], labels[test])
    assert [r["experiment"] for r in prediction_rows] == groups[test].tolist()
    tree = DecisionTreeClassifier(max_depth=4, min_samples_leaf=50,
                                  class_weight="balanced", random_state=42)
    tree.fit(features[train], labels[train])
    fuzzy = MamdaniSlipDetector().fit(features[train])
    results = {}
    for name, model in (("decision_tree", tree), ("mamdani_fuzzy", fuzzy)):
        def score(indices):
            return (model.predict_proba(features[indices])[:, 1]
                    if name == "decision_tree" else model.predict_score(features[indices]))
        validation_scores, test_scores = score(validation), score(test)
        threshold = best_f1_threshold(labels[validation], validation_scores)
        calculated = calculate_metrics(labels[test], test_scores, threshold)
        saved_scores = np.array([float(r[name + "_score"]) for r in prediction_rows])
        saved_threshold = float(saved_metrics[name]["threshold"])
        from_saved = calculate_metrics(labels[test], saved_scores, saved_threshold)
        for key, value in from_saved.items():
            assert np.isclose(value, float(saved_metrics[name][key]), rtol=0, atol=1e-12), (name, key, value)
        predicted = (test_scores >= threshold).astype(int)
        saved_predictions = np.array([int(r[name + "_prediction"]) for r in prediction_rows])
        assert np.array_equal(saved_scores >= saved_threshold, saved_predictions)
        results[name] = {"test": from_saved, "rerun_test": calculated,
                         "rerun_max_score_difference": float(np.max(np.abs(test_scores - saved_scores))),
                         "rerun_prediction_disagreements": int(np.sum(predicted != saved_predictions)),
                         "validation": calculate_metrics(labels[validation], validation_scores, threshold),
                         "confusion_matrix": confusion_matrix(labels[test], saved_predictions).tolist(),
                         "test_score_range": [float(test_scores.min()), float(test_scores.max())]}
    cases = build_survey_cases(features, labels, groups, train, test, prediction_rows)
    cases_by_sample = {c["sample_index"]: (i, c) for i, c in enumerate(cases)}
    sessions = []
    for path in sorted((base / "results/survey_responses").glob("*.csv")):
        rows = read_csv(path)
        assert len(rows) == 20
        answers = []
        for row in rows:
            case_index, case = cases_by_sample[int(row["sample_index"])]
            for key in ("true_slip", "decision_tree_prediction", "mamdani_fuzzy_prediction"):
                assert int(row[key]) == case[key]
            assert row["experiment"] == case["experiment"]
            assert np.allclose([float(row["shear_normal_index"]), float(row["shear_change_index"])], case["display_features"], atol=1e-12, rtol=0)
            answers.append({"case_index": case_index,
                            "human_answer": int(row["human_answer"]) if row["human_answer"] else None,
                            "confidence": int(row["confidence_1_to_5"])})
        scores = score_answers(cases, answers)
        definite = [r for r in rows if r["human_answer"]]
        matched_model_accuracy = {
            name: sum(r[name + "_prediction"] == r["true_slip"] for r in definite) / len(definite)
            for name in ("decision_tree", "mamdani_fuzzy")
        }
        sessions.append({"file": str(path.relative_to(ROOT)), "scores": scores,
                         "definite_count": len(definite),
                         "human_correct": sum(r["human_answer"] == r["true_slip"] for r in definite),
                         "matched_model_accuracy": matched_model_accuracy,
                         "confidence_values": sorted({int(r["confidence_1_to_5"]) for r in rows}),
                         "experiments": len({r["experiment"] for r in rows}),
                         "rows": rows})
    report = {
        "dataset": str(dataset.relative_to(ROOT)), "dataset_sha256": sha(dataset),
        "samples": len(labels), "experiments": len(set(groups)),
        "splits": {name: {"samples": len(indices), "experiments": len(set(groups[indices])),
                          "slip": int(labels[indices].sum()),
                          "no_slip": int(len(indices) - labels[indices].sum()),
                          "groups": sorted(set(groups[indices]))}
                   for name, indices in (("train", train), ("validation", validation), ("test", test))},
        "fuzzy_feature_min": fuzzy.feature_min.tolist(),
        "fuzzy_feature_max": fuzzy.feature_max.tolist(),
        "tree_depth": int(tree.get_depth()), "tree_leaves": int(tree.get_n_leaves()),
        "models": results, "survey_sessions": sessions,
        "versions": {"python": platform.python_version(), **{
            name: importlib.metadata.version(name)
            for name in ("numpy", "scipy", "scikit-learn", "h5py", "matplotlib", "streamlit")}},
        "source_hashes": {str(p.relative_to(ROOT)): sha(p) for p in (
            base / "train_decision_tree.py", base / "survey_app.py", base / "plot_evaluation.py",
            base / "results/metrics.csv", base / "results/test_predictions.csv")},
    }
    out = Path(__file__).with_name("verification.json")
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: report[key] for key in ("samples", "experiments", "splits", "models", "versions")}, indent=2))
    print("Verified saved prediction/metric consistency, split boundaries and survey records. See rerun differences separately.")
    print(f"Evidence saved to {out}")


if __name__ == "__main__":
    main()
