# Tactile slip detection: decision tree vs. Mamdani fuzzy system

**View this evaluation in GripLab.** From the repository root, run `python app/server.py` and open **Tactile slip evaluation**. Inspect the archived predictions for each grasp. Installing the dependencies below also enables scoring two features with the fitted Mamdani model. The score includes the names of any features clipped at their fitted training bounds.


This project compares two ways to classify **slip vs. no slip** from the real
uSkin tactile data in the
[ARQ-CRISP slip detection dataset](https://github.com/ARQ-CRISP/slip_detection_dataset_2021).
The dataset contains tactile sensor signals and manually annotated grasp/slip
events for a spool of solder, a brush, and a screwdriver.

> **Scope:** this dataset does not contain glasses, water volumes, grip force,
> or motor power. It cannot train or validate a model for predicting the power
> needed to hold a glass as it is filled. That application needs measurements
> from the intended gripper and glass (at minimum water mass/volume, force or
> motor command, and slip/success labels). This implementation uses the linked
> dataset for the related task it actually supports: tactile slip detection.

## Run in a dev container

Install Docker (Docker Desktop on macOS/Windows) and the
[VS Code Dev Containers extension](https://marketplace.visualstudio.com/items?itemName=ms-vscode-remote.remote-containers).
Start Docker, open this **`evaluation` folder** in VS Code, and run
**Dev Containers: Reopen in Container** from the Command Palette.

The container uses Python 3.12 and automatically installs `requirements.txt`.
It configures headless plotting, Python test discovery, and forwarding for the
Streamlit survey on port 8501. The evaluation folder is mounted from your
machine, so downloaded datasets, figures, and survey responses persist when
the container is rebuilt. The first setup requires internet access to download
the image and Python packages.

Run these commands in the container terminal:

```bash
python -m unittest discover -v
python train_decision_tree.py
python plot_evaluation.py --run-dir rerun
python -m streamlit run survey_app.py
```

After Streamlit starts, open `http://localhost:8501` or use the forwarded port
in VS Code's **Ports** panel. Stop the server with `Ctrl+C`.
Training downloads the dataset on its first run, as described below. If you
change `requirements.txt`, rerun `python -m pip install --user -r requirements.txt`
in the container or run **Dev Containers: Rebuild Container**.

## Run locally

The project uses Python 3.12. Install the dependencies and run the comparison:

```bash
python -m pip install -r requirements.txt
python train_decision_tree.py
```

The complete submission ZIP includes the original spool-of-solder HDF5 file
(about 143 MB) in `data/`. A repository checkout downloads it from the pinned
upstream dataset revision on first use. After installation, the bundled file
is sufficient for the spool evaluation and survey offline. Select other objects
and keep their results in separate directories with the following commands.

```bash
python train_decision_tree.py --dataset brush --output-dir rerun/brush
python train_decision_tree.py --dataset screwdriver --output-dir rerun/screwdriver
python train_decision_tree.py --dataset all --output-dir rerun/all
```

Use `--data-dir` for another recording location and `--seed` for a different
split. The default train command writes `rerun/metrics.csv` and
`rerun/test_predictions.csv`. GripLab and the survey use the archived files
under `results/`. Use `--output-dir` to keep multiple fresh runs for comparison.

## What is compared

- **Inputs:** mean shear magnitude divided by mean absolute normal signal,
  and mean absolute change in pin shear magnitude divided by the current mean
  absolute normal signal. Both are calculated across 18 three-axis pins. Samples
  with labels 2, 3, or 6 are excluded. Labels 1 and 5 mean slip; labels 0 and 4
  mean no slip.
- **Decision tree:** a shallow, class-balanced scikit-learn classifier.
- **Mamdani system:** low/high input membership sets, four rules that treat
  high shear change as elevated slip risk (especially with high shear relative
  to normal force), min implication/max aggregation, and centroid
  defuzzification. Feature scaling is learned from training experiments only.
- **Evaluation:** experiments (not individual adjacent samples) are separated
  into training, validation, and test groups. Both models select a
  validation-only threshold to maximize slip F1, then are evaluated on the same
  held-out test experiments.
- **Results:** `results/metrics.csv` contains accuracy, balanced accuracy,
  precision, recall, F1, average precision (AP), ROC AUC, and the selected
  threshold for the archived spool run. `results/test_predictions.csv` contains
  its test labels, scores and binary decisions. Fresh runs use the same schema.

## Create evaluation figures

Generate PNG and vector PDF charts for a fresh run from the same directory
as the training command.

```bash
python plot_evaluation.py --run-dir rerun
```

The generated figures appear in `rerun/figures/`. With no arguments, plotting
uses `rerun/` when it contains run outputs and otherwise reads `results/`.
To regenerate the archived figures in their own new directory, run
`python plot_evaluation.py --run-dir results --output-dir rerun/archive_figures`.
Curves use the continuous test scores. The confusion matrices use thresholded decisions.

## Run the human evaluation survey

The separate Streamlit app presents 20 balanced, blind examples from the
same held-out test experiments. Participants classify each tactile example
as slip, no slip, or not sure, and rate their confidence. Labels and both
model predictions are only revealed after all answers are submitted.

```bash
python -m pip install -r requirements.txt
python -m streamlit run survey_app.py --server.address 127.0.0.1
```

Open the local URL printed by Streamlit. The app does not collect names or
contact information. Completed responses are saved as one anonymous CSV per
session under `results/survey_responses/`; the app shows the human/model
comparison only after the survey is finished. These files are local to the
machine running the app and should be handled as research data. The default
survey is local-only; hosting it publicly requires a hosting service, persistent
storage, and suitable participant/privacy information.

The survey reads archived spool predictions directly. Each survey uses the same
fixed set of 20 held-out samples (10 per class) with
their display order shuffled per participant. This balanced sample is useful
for comparing slip and no-slip judgments. After completion the interface
compares the participant and both models on the same definitely answered
cases and gives both model counts across all 20.

Because slip labels are relatively rare, interpret recall, precision, F1 and
AP alongside accuracy. The dataset was collected with a
specific tactile sensor and robot setup; results do not directly transfer to a
glass-handling gripper.
