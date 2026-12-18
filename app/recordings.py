"""Read the evaluation pipeline's saved test outputs for the GripLab viewer."""
import csv
import gzip
import hashlib
import json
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
    result = {'models': models, 'runs': runs}
    # Saved labels, thresholds and decisions always come from the CSVs.
    # Only attach the optional input pairs when the entire row order matches.
    try:
        cache = json.loads(gzip.decompress(Path(__file__).with_name('touch.json.gz').read_bytes()))
        source = (directory / 'test_predictions.csv').read_bytes().replace(b'\r\n', b'\n')
        scaler = json.loads((directory.parent / 'mamdani_model.json').read_text(encoding='utf-8'))
        if (hashlib.sha256(source).hexdigest() == cache['predictions']
                and len(cache['features']) == count):
            result['scale'] = {'min': scaler['feature_min'], 'max': scaler['feature_max']}
            result['features'] = {}
            for row, pair in zip(csv.DictReader(source.decode('utf-8').splitlines()), cache['features']):
                result['features'].setdefault(row['experiment'], []).append(pair)
    except (OSError, EOFError, KeyError, TypeError, ValueError):
        pass  # A standalone results folder can still be inspected without a trace.
    return result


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
