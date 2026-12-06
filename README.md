# Fuzzy Robo Grip

GripLab brings two questions about a grasp into one local application. Open **Grip estimator** to see the inward force required under assumed mass and friction. Open **Tactile slip evaluation** to inspect recorded sensor evidence, compare a Mamdani classifier with a decision tree and score a new pair of tactile features.

## Run the combined app

From the repository root, use Python 3.12 for the full workbench.

```sh
python -m pip install -r evaluation/requirements.txt
python app/server.py
```

The browser opens at `http://127.0.0.1:8876`. The force estimator and recorded replay also run with the Python standard library alone. Live tactile scoring uses the fitted scaler and cutoff with the classifier in `evaluation/train_decision_tree.py`. The replay reads `evaluation/results/metrics.csv` and `test_predictions.csv`.

Try **Pose2 / Exp7** in the tactile view. Compare the two models’ detections and false alarms, then move the slider to inspect individual decisions. The recordings come from a spool of solder. The glass, phone and box in the estimator use illustrative mass and friction assumptions.

[Final report](submission/Fuzzy_Robo_Grip_Final_Report.pdf) · [Complete submission ZIP](submission/Fuzzy_Robo_Grip_Final_Implementation.zip) · [GripLab guide](app/README.md)

### Run the tactile evaluation

The evaluation uses Python 3.12 and the packages listed in
[`evaluation/requirements.txt`](./evaluation/requirements.txt). From the
repository root:

```bash
cd evaluation
python -m pip install -r requirements.txt
python train_decision_tree.py
python plot_evaluation.py --run-dir rerun
```

Training writes the new predictions and metrics to `evaluation/rerun/`. The plotting command reads that run and writes its figures alongside it. GripLab and the pilot use the published predictions in `evaluation/results/`. The submission ZIP includes the spool recording and a pinned environment for reproducing the evaluation. A source checkout downloads the recording on first use. See the [evaluation guide](./evaluation/README.md) for the other supported objects and the survey instructions.

## Scope and limitations

GripLab is a software estimate for a simplified static grasp, not a robot
controller or a guarantee of safe handling. Its example object and contact
values are illustrative assumptions, and it has no hardware validation.
Likewise, slip-detection results depend on the dataset and sensor setup and
should not be assumed to transfer to other grippers or tasks.
