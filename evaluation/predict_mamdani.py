"""Score a pair of pre-normalization tactile features using the fitted detector."""

import argparse
import json
import math
from pathlib import Path

import numpy as np

from train_decision_tree import FEATURE_NAMES, MamdaniSlipDetector


def load_model():
    path = Path(__file__).with_name("mamdani_model.json")
    parameters = json.loads(path.read_text(encoding="utf-8"))
    detector = MamdaniSlipDetector()
    detector.feature_min = np.asarray(parameters["feature_min"], dtype=float)
    detector.feature_max = np.asarray(parameters["feature_max"], dtype=float)
    return detector, float(parameters["threshold"])


def score_features(shear_normal_ratio, relative_shear_change):
    """Evaluate a raw feature pair and identify inputs outside the fitted scaling bounds."""
    detector, threshold = load_model()
    values = np.array([shear_normal_ratio, relative_shear_change], dtype=float)
    if not np.isfinite(values).all() or np.any(values < 0):
        raise ValueError("Enter two finite, nonnegative tactile features.")
    clipped = (values < detector.feature_min) | (values > detector.feature_max)
    score = float(detector.predict_score(values.reshape(1, 2))[0])
    return {
        "score": score,
        "threshold": threshold,
        "label": "slip" if score >= threshold else "no slip",
        "clipped_features": [name for name, outside in zip(FEATURE_NAMES, clipped) if outside],
    }


def nonnegative_feature(value):
    number = float(value)
    if not math.isfinite(number) or number < 0:
        raise argparse.ArgumentTypeError("expected a finite nonnegative feature value")
    return number


def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog="Example: python predict_mamdani.py 1.99 0.002",
    )
    parser.add_argument("shear_normal_ratio", type=nonnegative_feature,
                        help="mean shear magnitude divided by mean absolute normal signal")
    parser.add_argument("relative_shear_change", type=nonnegative_feature,
                        help="mean absolute change in shear magnitude divided by mean absolute normal signal")
    args = parser.parse_args()

    print(json.dumps(score_features(args.shear_normal_ratio, args.relative_shear_change)))


if __name__ == "__main__":
    main()
