"""Read the evaluation pipeline's saved test outputs for the GripLab viewer."""
import csv
import math
import sys
from pathlib import Path


def load_recordings(directory: Path):
    models = {}
    with (directory / 'metrics.csv').open(newline='', encoding='utf-8') as source:
        for row in csv.DictReader(source):
            models[row['model']] = {key: float(row[key]) for key in
                                    ('threshold', 'precision', 'recall', 'f1')}
    runs = {}
    with (directory / 'test_predictions.csv').open(newline='', encoding='utf-8') as source:
        for row in csv.DictReader(source):
            frames = runs.setdefault(row['experiment'], [])
            frames.append([int(row['true_slip']), float(row['mamdani_fuzzy_score']),
                           float(row['decision_tree_score'])])
    return {'models': models, 'runs': runs}



def evaluation_directory():
    app = Path(__file__).resolve().parent
    project = app.parent / 'evaluation'
    return project if (project / 'train_decision_tree.py').is_file() else app / 'evaluation'


def score_features(data):
    values = [data.get(key) for key in ('shear_normal_ratio', 'relative_shear_change')]
    if any(type(v) not in (float, int) or not math.isfinite(v) or v < 0 for v in values):
        raise ValueError('Enter two finite, nonnegative tactile features.')
    directory = str(evaluation_directory())
    if directory not in sys.path:
        sys.path.insert(0, directory)
    from predict_mamdani import load_model
    import numpy as np

    detector, threshold = load_model()
    score = float(detector.predict_score(np.array([values], dtype=float))[0])
    return {'score': score, 'threshold': threshold, 'label': 'Slip' if score >= threshold else 'No slip'}
