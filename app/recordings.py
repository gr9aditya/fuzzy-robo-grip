"""Read the evaluation pipeline's saved test outputs for the GripLab viewer."""
import csv
import math
import sys
from pathlib import Path


def load_recordings(directory: Path):
    models = {}
    expected_samples = {}
    with (directory / 'metrics.csv').open(newline='', encoding='utf-8') as source:
        for row in csv.DictReader(source):
            models[row['model']] = {key: float(row[key]) for key in
                                    ('threshold', 'precision', 'recall', 'f1')}
            expected_samples[row['model']] = int(row['test_samples'])
    model_order = ('mamdani_fuzzy', 'decision_tree')
    if any(name not in models for name in model_order):
        raise ValueError('The recordings require metrics for both detectors.')
    runs = {}
    with (directory / 'test_predictions.csv').open(newline='', encoding='utf-8') as source:
        for row in csv.DictReader(source):
            truth = int(row['true_slip'])
            if truth not in (0, 1):
                raise ValueError('Invalid tactile reference label.')
            frame = [truth]
            for name in model_order:
                score = float(row[f'{name}_score'])
                stored = int(row[f'{name}_prediction'])
                if not math.isfinite(score) or stored != int(score >= models[name]['threshold']):
                    raise ValueError(f'Saved decisions and thresholds disagree for {name}.')
                frame.append(score)
            frames = runs.setdefault(row['experiment'], [])
            frames.append(frame)
    count = sum(len(frames) for frames in runs.values())
    if not count or any(expected_samples[name] != count for name in model_order):
        raise ValueError('Tactile predictions and metrics have different test sample counts.')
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
    from predict_mamdani import score_features as score_fitted_model

    result = score_fitted_model(*values)
    result['label'] = result['label'].capitalize()
    return result
