"""Build the reviewed Word report from source data and verified calculations.

Run with the isolated Conda environment containing python-docx.
"""
from pathlib import Path
import json

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT

ROOT = Path(__file__).resolve().parents[2]
SUPPORT = Path(__file__).resolve().parent
EVIDENCE = json.loads((SUPPORT / "verification.json").read_text())
FIGURES = ROOT / "evaluation/results/figures"
OUTPUT = ROOT / "docs/Robotic_Gripper_EVAL_Report.docx"
NAVY = "15354D"
TEAL = "167D8D"
GRAY = "52616B"
doc = Document()


def paragraph(text="", style=None):
    return doc.add_paragraph(text, style)


def heading(text, level=1):
    return doc.add_heading(text, level)


def page(title):
    heading(title).paragraph_format.page_break_before = True


def equation(text):
    p = paragraph()
    p.paragraph_format.left_indent = Inches(0.15)
    subscripts = dict(zip("₀₁₂₃₄₅₆₇₈₉ᵢⱼₖᵣ", "0123456789ijkr"))
    superscripts = {"²": "2", "⁻": "−", "⁸": "8"}
    for char in text:
        r = p.add_run(subscripts.get(char, superscripts.get(char, char)))
        r.font.name = "Calibri"
        r.font.size = Pt(10.5)
        if char in subscripts:
            r.font.subscript = True
        elif char in superscripts:
            r.font.superscript = True
    return p


def table(headers, rows, widths=None, size=10):
    t = doc.add_table(rows=1, cols=len(headers))
    t.autofit = False
    t.style = "Table Grid"
    for index, text in enumerate(headers):
        cell = t.rows[0].cells[index]
        cell.text = str(text)
        shade = OxmlElement("w:shd")
        shade.set(qn("w:fill"), NAVY)
        cell._tc.get_or_add_tcPr().append(shade)
        for run in cell.paragraphs[0].runs:
            run.font.color.rgb = RGBColor.from_string("FFFFFF")
            run.bold = True
    repeat = OxmlElement("w:tblHeader")
    t.rows[0]._tr.get_or_add_trPr().append(repeat)
    for row_index, row in enumerate(rows):
        cells = t.add_row().cells
        for col_index, value in enumerate(row):
            cells[col_index].text = str(value)
            if row_index % 2 == 0:
                shade = OxmlElement("w:shd")
                shade.set(qn("w:fill"), "F0F5F8")
                cells[col_index]._tc.get_or_add_tcPr().append(shade)
    for row in t.rows:
        no_split = OxmlElement("w:cantSplit")
        row._tr.get_or_add_trPr().append(no_split)
        for index, cell in enumerate(row.cells):
            if widths:
                cell.width = Inches(widths[index])
            for p in cell.paragraphs:
                p.paragraph_format.space_after = Pt(4)
                p.paragraph_format.space_before = Pt(4)
                p.paragraph_format.line_spacing = 1.0
                for run in p.runs:
                    run.font.size = Pt(size)
    if widths:
        for col, width in zip(t.columns, widths):
            col.width = Inches(width)
    paragraph().paragraph_format.space_after = Pt(0)
    return t


def figure(path, caption, width=6.55):
    p = paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    inline = p.add_run().add_picture(str(path), width=Inches(width))
    inline._inline.docPr.set("descr", caption)
    p = paragraph(caption, "Caption")
    p.paragraph_format.keep_with_next = False


def link(p, text, url):
    relationship = p.part.relate_to(url, RT.HYPERLINK, is_external=True)
    h = OxmlElement("w:hyperlink")
    h.set(qn("r:id"), relationship)
    r = OxmlElement("w:r")
    props = OxmlElement("w:rPr")
    color = OxmlElement("w:color")
    color.set(qn("w:val"), TEAL)
    props.append(color)
    r.append(props)
    text_element = OxmlElement("w:t")
    text_element.text = text
    r.append(text_element)
    h.append(r)
    p._p.append(h)


def reference(number, text, url, label=None):
    p = paragraph(f"[{number}] {text} ")
    p.paragraph_format.space_after = Pt(12)
    link(p, label or url, url)


def setup():
    section = doc.sections[0]
    section.page_width, section.page_height = Inches(8.27), Inches(11.69)
    section.top_margin, section.bottom_margin = Inches(0.75), Inches(0.70)
    section.left_margin = section.right_margin = Inches(0.85)
    section.header_distance = section.footer_distance = Inches(0.3)
    section.different_first_page_header_footer = True
    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)
    normal.font.color.rgb = RGBColor.from_string("25323C")
    normal.paragraph_format.line_spacing = 1.08
    normal.paragraph_format.space_after = Pt(8)
    normal.paragraph_format.widow_control = True
    for name, size in (("Heading 1", 19), ("Heading 2", 12.5), ("Heading 3", 11)):
        styles[name].font.name = "Calibri"
        styles[name].font.size = Pt(size)
        styles[name].font.color.rgb = RGBColor.from_string(NAVY if name == "Heading 1" else TEAL)
        styles[name].paragraph_format.space_before = Pt(12)
        styles[name].paragraph_format.space_after = Pt(7)
        styles[name].paragraph_format.keep_with_next = True
    styles["Caption"].font.size = Pt(9)
    styles["Caption"].font.color.rgb = RGBColor.from_string(GRAY)
    styles["Caption"].font.italic = False
    styles["Caption"].paragraph_format.space_after = Pt(11)
    header = section.header.paragraphs[0]
    header.text = "FUZZY ROBO GRIP  /  TACTILE SLIP EVALUATION"
    header.runs[0].font.size = Pt(8)
    header.runs[0].font.color.rgb = RGBColor.from_string(GRAY)
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    footer.add_run("Fuzzy Sets and Systems 1   •   ")
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    footer._p.append(fld)
    for run in footer.runs:
        run.font.size = Pt(8)
    doc.core_properties.title = "Development and Evaluation of a Mamdani Fuzzy System for Robotic Tactile Slip Detection"
    doc.core_properties.author = "Aditya Deshpande; Vilas Harapanahalli; Matin Mahmoudzadeh"
    doc.core_properties.subject = "Fuzzy theory artifact: development, held-out evaluation and human pilot"
    doc.core_properties.keywords = "Mamdani, fuzzy logic, slip detection, decision tree, evaluation"
    doc.core_properties.comments = "Prepared from the evaluation source code and saved results; obsolete simulation and dummy survey content excluded."


def main():
    setup()
    paragraph("PROJECT REPORT").runs[0].font.color.rgb = RGBColor.from_string(TEAL)
    paragraph()
    p = paragraph()
    r = p.add_run("Development and Evaluation\nof a Mamdani Fuzzy System\nfor Robotic Tactile\nSlip Detection")
    r.bold = True
    r.font.size = Pt(29)
    r.font.color.rgb = RGBColor.from_string(NAVY)
    p.paragraph_format.space_after = Pt(20)
    paragraph("Decision-tree baseline and an anonymous human evaluation pilot", "Subtitle")
    paragraph("Course: Fuzzy Sets and Systems 1")
    paragraph("Team members\nAditya Deshpande\nVilas Harapanahalli\nMatin Mahmoudzadeh")
    paragraph("Report reviewed: 28 November 2026")
    heading("Abstract", 2)
    paragraph("This project develops a two-input Mamdani fuzzy classifier for slip detection from recorded robotic tactile signals. Four linguistic rules, min/max inference and centroid defuzzification produce a continuous slip score. A shallow decision tree supplies an interpretable learned baseline. Both methods use the same features and experiments, with thresholds selected on validation data only. The held-out test set contains 14,942 samples from six spool-of-solder grasp experiments. The fuzzy detector achieves precision 0.520 and average precision 0.355, while the tree achieves recall 0.671 and F1 0.474. The fuzzy detector misses 81.2% of slip samples at its selected threshold; neither model demonstrates strong overall discrimination. One anonymous 20-case human session illustrates the survey workflow and provides descriptive results only. The work evaluates recorded-signal classification, not closed-loop force control or physical grasp safety.")

    page("1. Introduction and evaluation scope")
    paragraph("Robotic grasping requires information about whether contact remains stable. Tactile slip detection can provide feedback for later corrective action, but detecting slip and controlling grip force are separate tasks. This report evaluates the detector implemented in the evaluation folder: a Mamdani fuzzy system compared with a supervised decision tree on real, previously recorded tactile data.")
    paragraph("The fuzzy artifact translates two numerical indicators into overlapping linguistic descriptions and combines four explicit rules into a crisp score. This makes the complete inference mechanism inspectable. The aim is to develop and evaluate an artifact based on fuzzy theory, and to identify its actual strengths and failures through measurements rather than assume that fuzzy reasoning improves performance.")
    heading("1.1 Research questions", 2)
    for text in (
        "RQ1. How accurately does the Mamdani system classify slip and no-slip samples from held-out grasp experiments, compared with a shallow decision tree using the same inputs?",
        "RQ2. What precision–recall trade-off appears at the validation-selected thresholds, and how do the continuous scores rank slip samples?",
        "RQ3. How does one human session on a balanced, blinded subset compare descriptively with the two models, and what can that pilot establish?",
    ):
        paragraph(text)
    heading("1.2 Artifact and evidence", 2)
    table(["Component", "Purpose and evidence"], [
        ("Fuzzy detector", "MamdaniSlipDetector in evaluation/train_decision_tree.py; four rules and a continuous output."),
        ("Technical evaluation", "Grouped train/validation/test split; metrics.csv, test_predictions.csv and four figures."),
        ("Human evaluation", "Streamlit survey_app.py; one completed 20-row response CSV and the supplied screenshot."),
    ], [1.35, 5.2])
    paragraph("The repository also contains GripLab, a static grip-force estimator using a separate Sugeno interpolation. Its force estimates are not validated by this tactile dataset. The present experiment contains no glass-filling trial, motor-power prediction, force-cap comparison or hardware control loop. Fixed-force and threshold controllers are not evaluated in the current code. All reported performance measurements below refer to tactile classification.")

    page("2. Dataset and preparation")
    heading("2.1 Source and recorded task", 2)
    paragraph("The ARQ-CRISP slip-detection dataset was collected during autonomous pick-and-place using a UR5 arm, an EZGripper and a uSkin tactile sensor. The sensor has 18 sensing pins in a 3 × 6 arrangement, with three axes per pin and recordings at 180 Hz. The public collection covers a spool of solder, a brush and a screwdriver, each in three poses with ten experiments per pose [5, 6].")
    paragraph("This report uses only slipDataset_SpoolSolder_tactile.h5, the default object selected by the code. Brush, screwdriver and combined-object results are not reported. The local file yields 90,053 retained samples from 30 experiments. HDF5 experiment groups supply tactile_data_raw and tactile_slips_label. The inputs used here are raw tactile channels; the experiment does not convert them into calibrated grip forces in newtons.")
    heading("2.2 Labels and derived features", 2)
    paragraph("The implemented binary mapping treats original labels 1 and 5 as slip (positive class, y = 1), and labels 0 and 4 as no slip (y = 0). Labels 2, 3 and 6 are excluded. Feature extraction is performed on each full experiment before filtering labels, so the preceding reading is the previous recorded sample, not necessarily the previous retained sample.")
    paragraph("For pin i and sample t, let aᵢ, bᵢ and cᵢ denote the three raw channels. The script computes:")
    equation("sᵢ(t) = √(aᵢ(t)² + bᵢ(t)²);   nᵢ(t) = |cᵢ(t)|")
    equation("x₁(t) = meanᵢ sᵢ(t) / max(meanᵢ nᵢ(t), 10⁻⁸)")
    equation("x₂(t) = meanᵢ |sᵢ(t) − sᵢ(t−1)| / max(meanᵢ nᵢ(t), 10⁻⁸)")
    paragraph("x₁ is the shear-to-normal signal ratio. x₂ summarizes the change in shear relative to the current normal signal; its first value in each experiment is zero. It is a sample-to-sample change, not a time derivative or a slip velocity. These two summary features discard spatial patterns across the sensor.")
    heading("2.3 Experiment-separated partitions", 2)
    table(["Partition", "Experiments", "Samples", "Slip", "No slip"], [
        ("Training", 18, "58,530", "12,297", "46,233"),
        ("Validation", 6, "16,581", "3,102", "13,479"),
        ("Test", 6, "14,942", "4,496", "10,446"),
    ], [1.25, 1.05, 1.05, 1.05, 1.15], size=10)
    paragraph("GroupShuffleSplit reserves 20% of experiments for testing (seed 42), then 25% of the remaining experiments for validation (seed 43). Thus the experiment proportions are 60/20/20, while sample proportions differ because recording lengths vary. No experiment crosses partitions. Poses can occur in more than one partition: this tests unseen experiments of the same object, not unseen objects or poses.")

    page("3. Development of the fuzzy artifact")
    heading("3.1 Training-only scaling and fuzzification", 2)
    paragraph("For each feature k, the training set supplies its 1st and 99th percentiles, denoted q01[k] and q99[k]. A minimum range of 10⁻⁸ prevents division by zero. The same fitted bounds transform validation and test samples. Values outside the bounds are clipped:")
    equation("z[k] = clip((x[k] − q01[k]) / max(q99[k] − q01[k], 1e−8), 0, 1)")
    paragraph("Both normalized inputs use Low and High membership functions. Here clip(v, 0, 1) limits v to the interval [0, 1]:")
    equation("μLow(z) = clip((0.60 − z) / 0.35, 0, 1)")
    equation("μHigh(z) = clip((z − 0.25) / 0.40, 0, 1)")
    paragraph("Low is fully active at or below 0.25 and vanishes at 0.60. High starts at 0.25 and reaches full activation at 0.65. Their overlap supports gradual rule activation. The membership parameters and rule consequents are fixed by the implementation; only scaling bounds and the final classification threshold are data-dependent.")
    heading("3.2 Complete rule base", 2)
    table(["Rule", "Shear/normal ratio", "Relative shear change", "Output risk"], [
        ("R1", "Low", "Low", "Low"),
        ("R2", "Low", "High", "Medium"),
        ("R3", "High", "Low", "Low"),
        ("R4", "High", "High", "High"),
    ], [0.55, 1.9, 2.45, 1.65])
    paragraph("The rule logic assumes that rapid shear change is more informative about slip than a high shear ratio alone. High change gives Medium risk when the ratio is Low and High risk when both are High. A High ratio with Low change still produces Low risk. These are explicit modeling assumptions, not rules learned from slip labels.")
    heading("3.3 Mamdani inference and defuzzification", 2)
    paragraph("The output universe has 101 equally spaced values u from 0 to 1. Low risk is a left-shoulder triangle with parameters (0, 0, 0.5), Medium is triangular (0.25, 0.5, 0.75), and High is a right-shoulder triangle (0.5, 1, 1). Each rule fires at the minimum of its two antecedent memberships. Min implication clips its output set, and max aggregation combines the clipped sets.")
    equation("αᵣ = min(μAᵣ(z₁), μBᵣ(z₂));   μagg(u) = maxᵣ min(αᵣ, μCᵣ(u))")
    equation("score = Σⱼ uⱼ μagg(uⱼ) / Σⱼ μagg(uⱼ)")
    paragraph("The last expression is the implemented discrete centroid. A sample is classified as slip when its score is at least the validation-selected threshold. This is a fuzzy risk score, not a calibrated probability. Glossas and Aspragathos [4] provide earlier motivation for tactile fuzzy grasp control; this project implements its own simpler classifier and does not reproduce their controller.")

    page("4. Decision-tree baseline and protocol")
    heading("4.1 Justification for selecting the decision tree", 2)
    paragraph("A decision tree is a relevant baseline for tactile slip detection. Hakkak et al. [1] used a decision-tree classifier within a slip-detection and force-control system for a prosthetic hand. Hu et al. [2] compared decision trees, SVM, Random Forest and KNN for slip detection. Their decision tree had the lowest reported inference time in that comparison: 0.29 ms, versus 0.33, 0.54 and 0.94 ms respectively. Those timings belong to their sensor, features and hardware; inference latency is not measured in this project.")
    paragraph("Decision trees also provide inspectable decision paths. Alvanpour et al. [3] discuss them as intrinsically interpretable models in robotic grasp failure prediction. A shallow tree therefore offers a useful comparison with explicit fuzzy rules: both mechanisms can be inspected, while the tree obtains its splits from labeled data and the fuzzy model uses a specified linguistic rule base.")
    paragraph("The objective is to compare the implemented fuzzy detector with one lightweight, interpretable learned strategy, rather than identify the best machine-learning algorithm. More complex architectures and extensive hyperparameter optimization are outside this evaluation. The results cannot establish that fuzzy methods outperform machine learning in general. The current experiment compares two classifiers; it makes no measured comparison with fixed-force or threshold-based force controllers.")
    heading("4.2 Implemented configuration", 2)
    paragraph("DecisionTreeClassifier uses max_depth = 4, min_samples_leaf = 50, class_weight = 'balanced' and random_state = 42. The two unscaled features are identical to the fuzzy detector’s inputs. The tree is fitted on training samples only. predict_proba supplies the positive-class score; class balancing means this score should not be assumed to be a calibrated estimate of the natural slip probability.")
    heading("4.3 Threshold selection and measures", 2)
    paragraph("Each model produces continuous validation scores. best_f1_threshold selects the threshold maximizing slip F1 on that partition, using predictions score ≥ threshold. If multiple candidate thresholds share the maximum, the implementation takes the first one returned by the ascending threshold sequence. Test labels do not participate in threshold selection. The selected thresholds in the saved run are 0.5012424002 for the tree and 0.1658054700 for the fuzzy system.")
    paragraph("Precision measures the fraction of slip predictions that are correct; recall measures the fraction of actual slips detected. F1 is their harmonic mean. Balanced accuracy averages slip recall and no-slip recall. Overall accuracy is included but can be misleading under class imbalance. ROC-AUC summarizes score ranking across false-positive rates. Average precision (AP) summarizes the precision–recall curve using recall increments, as calculated by average_precision_score; it is not the trapezoidal area under a plotted PR curve. The saved code and earlier figures used the shorthand PR-AUC for this AP value.")
    paragraph("All metrics use slip as the positive class. The same six held-out experiments are used for both models. There is one experiment split and one seed; no cross-validation, confidence interval or statistical significance claim is made.")

    page("5. Technical evaluation: overall results")
    paragraph("Table 1 reports the supplied saved run. Every metric was independently recomputed from test_predictions.csv and the saved thresholds and agrees with metrics.csv. All four report figures are generated from these same saved outputs.")
    table(["Measure", "Decision tree", "Mamdani fuzzy"], [
        ("Accuracy", "55.25%", "70.35%"),
        ("Balanced accuracy", "58.62%", "55.66%"),
        ("Slip precision", "0.367", "0.520"),
        ("Slip recall", "0.671", "0.188"),
        ("Slip F1", "0.474", "0.276"),
        ("Average precision (AP)", "0.318", "0.355"),
        ("ROC-AUC", "0.561", "0.533"),
        ("Validation-selected threshold", "0.5012424002", "0.1658054700"),
    ], [3.15, 1.7, 1.7])
    paragraph("Table 1. Test-set results for 14,942 samples from six experiments. AP and ROC-AUC use continuous scores; the other performance measures use the saved validation-selected thresholds.", "Caption")
    figure(FIGURES / "metric_comparison.png", "Figure 1. Held-out performance comparison. The AP bar is the average_precision value in metrics.csv. Values are rounded for display; Table 1 provides additional precision.")
    paragraph("There is no single winner across measures. The fuzzy detector is more precise when it raises a slip alarm, but the tree detects substantially more slip samples. The tree consequently has higher F1 and balanced accuracy at the selected operating points. AP favors the fuzzy ranking, whereas ROC-AUC favors the tree. These describe different aspects of performance and are not contradictory.")

    page("6. Error analysis: confusion matrices")
    figure(FIGURES / "confusion_matrices.png", "Figure 2. Test confusion matrices. Rows are reference classes and columns are predicted classes. Cell values are counts; parentheses show percentages within each reference-class row. Both panels use one common count colour scale.")
    table(["Count", "Decision tree", "Mamdani fuzzy"], [
        ("True no slip (TN)", "5,238", "9,668"),
        ("False slip alarms (FP)", "5,208", "778"),
        ("Missed slips (FN)", "1,479", "3,652"),
        ("Detected slips (TP)", "3,017", "844"),
    ], [3.15, 1.7, 1.7])
    heading("6.1 Consequences of the operating points", 2)
    paragraph("The tree detects 67.1% of slip samples and misses 32.9%, but labels 49.9% of no-slip samples as slip. It generates 8,225 slip predictions, of which 5,208 are false alarms. Its lower precision therefore reflects a large false-alarm burden.")
    paragraph("The fuzzy detector correctly rejects 92.6% of no-slip samples and raises 1,622 slip alarms. Of those alarms, 844 are correct, giving precision 52.0%. However, it misses 3,652 of 4,496 slip samples, or 81.2%. Its higher overall accuracy is primarily associated with predicting no slip much more often. This behavior would be a serious limitation for a detector intended to trigger slip recovery.")
    heading("6.2 Accuracy baseline", 2)
    paragraph("An always-no-slip prediction would be correct on 10,446/14,942 samples, or 69.91%, with balanced accuracy 0.500 and slip recall zero. This is an analytical reference calculated from the class counts, not an additional trained model. Fuzzy accuracy of 70.35% improves on it by only 0.44 percentage points. Therefore, 70% accuracy alone would substantially overstate the detector’s usefulness.")
    paragraph("False alarms and missed slips have different practical costs. No application-specific cost function or minimum recall requirement was specified in the code. Choosing a deployment threshold would require that requirement and independent validation; the test set should not be reused to tune a replacement threshold.")

    page("7. Score ranking: precision–recall")
    figure(FIGURES / "precision_recall.png", "Figure 3. Precision–recall curves from held-out continuous scores. The dotted reference is the test slip prevalence, 4,496/14,942 = 0.301. Legend AP values are average precision, not trapezoidal PR areas.", width=6.0)
    heading("7.1 Interpretation", 2)
    paragraph("The fuzzy system has AP 0.355 compared with 0.318 for the tree. Both values are above the prevalence reference of 0.301, but by modest amounts. The fuzzy curve provides higher precision over part of the low-recall region; the curves cross, so the fuzzy ranking does not dominate the tree over the entire recall range.")
    paragraph("A detector can rank some high-risk samples well while still perform poorly at one selected threshold. This explains why higher fuzzy AP coexists with lower fuzzy F1 and recall in Table 1. The selected threshold came from a different set of experiments. It is not the threshold that would maximize F1 on these test labels, and it was deliberately not reselected using them.")
    heading("7.2 Threshold transfer between experiments", 2)
    paragraph("The fuzzy model reproduces the saved run to numerical precision in the review environment. At its selected threshold, validation recall is 0.476 and F1 is 0.516, whereas test recall is 0.188 and F1 is 0.276. Validation balanced accuracy is 0.696, dropping to 0.557 on test. This observed deterioration shows that the selected operating point transfers poorly to these held-out experiments. It is consistent with differences between partitions, but does not identify a single cause.")
    paragraph("Slip prevalence also changes: 21.0% in training, 18.7% in validation and 30.1% in test. Group separation prevents adjacent samples of one experiment from appearing on both sides of a split, but does not guarantee matching class frequencies or feature distributions. More experiment splits are needed to assess stability.")

    page("8. Score ranking: ROC analysis")
    figure(FIGURES / "roc_curve.png", "Figure 4. Receiver operating characteristic curves for the saved test scores. The diagonal marks a chance ranking with AUC 0.500. Tree AUC is 0.561 and fuzzy AUC is 0.533.")
    paragraph("The tree’s ROC-AUC is numerically higher than the fuzzy system’s, but both are close to 0.5. The continuous scores therefore show limited discrimination across the full range of possible thresholds in this test split. The observed differences are descriptive; their statistical significance was not assessed.")
    paragraph("ROC-AUC considers true-positive rate against false-positive rate, while the precision–recall analysis emphasizes the reliability of positive slip alarms. Different numerical rankings across those summaries are possible, especially when class frequencies differ. Reporting both curves and the thresholded confusion matrices avoids reducing the comparison to one favorable score.")
    heading("8.1 Answer to the technical research questions", 2)
    paragraph("For RQ1, the four-rule fuzzy artifact is operational and evaluable, but it does not establish stronger overall held-out performance than the shallow tree. For RQ2, the fuzzy operating point favors fewer false alarms at the cost of many missed slips. The tree offers greater recall and higher F1, while fuzzy AP is higher. Neither model provides evidence of reliable slip detection suitable for physical control in its current evaluated form.")
    paragraph("The evaluation does not measure grasp success, slip duration, force efficiency, sensor-to-actuator delay or prevention of object damage. A successful slip classification would be only one component of a complete control system. Those downstream outcomes would require a separate implementation and experiment.")

    page("9. Human evaluation: method and pilot results")
    heading("9.1 Survey procedure", 2)
    paragraph("The Streamlit app selects a fixed set of 20 held-out samples: ten slip and ten no-slip cases. Selection uses NumPy’s random generator with seed 2026 and sampling without replacement within each class. The same cases are reused across sessions, while a session-specific UUID seeds a shuffled display order. The supplied session spans five held-out experiments.")
    paragraph("Before starting, the participant sees an explanation of the two tactile indicators and acknowledges participation. Each case displays the two training-scaled indices as bars from 0 to 1. The participant chooses Slip, No slip or Not sure and records confidence from 1 (guessing) to 5 (very confident). Reference labels and both model predictions are hidden until all cases are answered. The app then writes one anonymous CSV per completed session and reveals the comparison. It requests no names or contact details.")
    paragraph("These displays show summary values for an individual sample, not a raw time trace, video or physical grasp. The task measures a person’s interpretation of those indicators. It is not a usability questionnaire about GripLab, a preference survey about fuzzy control, or a test of natural human tactile perception.")
    heading("9.2 Available observations", 2)
    table(["Measure", "Result and denominator"], [
        ("Completed anonymous sessions", "1; participant background/recruitment not recorded"),
        ("Human definite answers", "17/20 (85% answer coverage)"),
        ("Human Not sure", "3/20 (15%)"),
        ("Human accuracy on definite answers", "8/17 = 47.1%"),
        ("Human balanced accuracy, definite subset", "49.3%"),
        ("Decision-tree accuracy, all survey cases", "13/20 = 65.0%"),
        ("Fuzzy accuracy, all survey cases", "10/20 = 50.0%"),
        ("Confidence", "3/5 on every case, including abstentions"),
    ], [3.25, 3.3], size=9.7)
    paragraph("Table 2. Pilot results recomputed from the complete saved response CSV. The screenshot rounds human accuracy to 47%. Session count does not establish a distinct recruited participant count.", "Caption")
    paragraph("Human accuracy excludes Not sure, whereas the app’s model accuracies use all 20 cases. For a comparison using exactly the same 17 definite cases, tree accuracy is 11/17 = 64.7% and fuzzy accuracy is 8/17 = 47.1%. The definite subset contains nine slip and eight no-slip cases; the human identifies one of the nine slips and seven of the eight no-slip cases correctly. Abstention must therefore be reported alongside accuracy.")

    page("10. Human evaluation: screenshot and interpretation")
    figure(ROOT / "docs/Screenshot 2026-11-24 at 23.20.24.png", "Figure 5. Supplied completion screenshot of the tactile slip survey. The visible summary shows 15% Not sure, rounded human accuracy 47%, tree accuracy 65% and Mamdani accuracy 50%. The table viewport displays only part of the 20-case session; Table 2 and Appendix A use the complete CSV.")
    heading("10.1 What the pilot establishes", 2)
    paragraph("The screenshot and response record demonstrate the implemented workflow: answers are collected, anonymous records are saved, and model/reference answers are revealed after completion. The numerical summary is consistent with the source CSV. Appendix A gives the complete session so the denominators can be checked.")
    paragraph("For RQ3, the tree’s descriptive accuracy is higher in this one session. The fuzzy detector and the human have equal accuracy on the 17 definite cases. There is no basis for a general human-versus-model conclusion from one session and 20 deliberately selected cases. It is also unknown whether this was a recruitment session or a demonstration run, since the record contains no recruitment information.")
    heading("10.2 Limits of the comparison", 2)
    paragraph("The balanced case set has a 50% slip rate, unlike the 30.1% slip rate in the full test set. Its model accuracies are therefore not substitutes for the full-set metrics. Selected samples can share an experiment and are not independent grasps. The confidence slider remained at its default value of 3 in every response, so these observations do not establish meaningful confidence calibration.")
    paragraph("A larger study would require a defined recruitment and instruction protocol, more completed sessions, an analysis of class-specific performance and abstention, and uncertainty estimates that account for the repeated case set. The present pilot supports a procedural demonstration and descriptive comparison only.")

    page("11. Discussion, limitations and next steps")
    heading("11.1 What the artifact demonstrates", 2)
    paragraph("The implementation demonstrates all main stages of a Mamdani fuzzy classifier: training-derived scaling, overlapping input memberships, an explicit rule base, min/max inference, centroid defuzzification and a validation-selected decision threshold. Its four rules are easy to inspect, and its continuous score permits a comparison across operating points. These are concrete development outcomes even though predictive performance is limited.")
    paragraph("The measured trade-off is clear. Fuzzy precision and AP are higher in the saved test results, but its selected operating point misses most slips. The tree detects more slips and has higher F1 and balanced accuracy, while producing many false alarms. Neither the technical results nor the human pilot justify a broad superiority claim for fuzzy control, machine learning or people.")
    heading("11.2 Threats to validity", 2)
    for text in (
        "Restricted data coverage. Only one object and one sensor setup are evaluated. Train and test contain different experiments but can share poses. Generalization to unseen objects, sensors and real grippers remains untested.",
        "Dependence and split sensitivity. Thousands of time samples come from only six test experiments. Sample-level metrics weight longer experiments more heavily, and adjacent readings are correlated. One split supplies no estimate of variability across experiments.",
        "Feature and rule assumptions. Averaging the 18 pins removes spatial information. Division by small normal readings can amplify the features; percentile clipping can collapse extreme values. The four rules and membership shapes were not optimized or ablated.",
        "Baseline scope. A depth-four tree with a minimum leaf size of 50 is one deliberately small learned comparator. Its result cannot represent all machine-learning approaches. No latency measurement or extensive hyperparameter search was performed.",
        "Human evidence. One anonymous session, a fixed balanced subset and default confidence ratings do not support representative human-performance or usability claims. Recruitment and participant expertise are not recorded.",
        "Reproducibility. Saved metrics are internally consistent and fuzzy classifications reproduce exactly. The reviewed tree retraining differs from the saved tree run; Section 12 records that unresolved provenance limitation.",
    ):
        paragraph(text)
    heading("11.3 Prioritized improvements and conclusion", 2)
    paragraph("First preserve a complete run manifest, fitted models and exact package versions to resolve tree retraining differences. Then repeat grouped evaluation across seeds and objects, report per-experiment outcomes and uncertainty, and compare richer temporal/spatial features and alternative fuzzy rules using training and validation data only. Specify acceptable missed-slip and false-alarm costs before selecting an operating point. A closed-loop grasping study would be a separate next stage.")
    paragraph("The project fulfills the technical aim of developing and evaluating a fuzzy-theory artifact. Its defensible conclusion is that this transparent, simple fuzzy detector exposes a precision–recall trade-off but shows weak held-out slip discrimination. More validation is needed before connecting it to a physical control task.")

    page("12. Reproducibility and verification")
    heading("12.1 Source files and checks", 2)
    paragraph("The report is grounded in evaluation/train_decision_tree.py, survey_app.py, plot_evaluation.py, README.md, results/metrics.csv, results/test_predictions.csv, the four plot pairs, and the completed survey CSV. docs/report_support/verify_evaluation.py recomputes the saved metrics, verifies group separation, aligns every saved test label and experiment with the HDF5 split, and checks all survey cases and answers. Its machine-readable record is verification.json.")
    paragraph("All eight existing evaluation unit tests pass. They cover feature extraction, label filtering, disjoint grouped splitting, fuzzy responses, balanced survey selection, stale-prediction detection, abstention scoring and valid survey sample counts. These are software checks, not evidence of physical grasp performance. The confusion-matrix figure was regenerated with a common count colour scale; the metric bar chart now labels AP as Average precision.")
    heading("12.2 Commands in an isolated Conda environment", 2)
    paragraph("From the repository root, use the project’s documented Python 3.12 environment. The following commands create a separate environment and preserve existing results by writing a new run to a different directory:")
    for line in (
        "conda create -n fuzzy-eval python=3.12 pip",
        "conda activate fuzzy-eval",
        "python -m pip install -r evaluation/requirements.txt",
        "python -m unittest discover -s evaluation -v",
        "python evaluation/train_decision_tree.py \\\n  --dataset spool_solder --seed 42 \\\n  --output-dir evaluation/results_reproduced",
        "python evaluation/plot_evaluation.py \\\n  --predictions evaluation/results_reproduced/test_predictions.csv \\\n  --metrics evaluation/results_reproduced/metrics.csv \\\n  --output-dir evaluation/results_reproduced/figures",
        "python -m streamlit run evaluation/survey_app.py",
    ):
        p = paragraph(line)
        p.paragraph_format.space_after = Pt(4)
        for r in p.runs:
            r.font.name = "Consolas"
            r.font.size = Pt(8.4)
    paragraph("The survey is hard-coded to the default spool-of-solder dataset and split seed 42, and reads the original results/test_predictions.csv. A new training run saved elsewhere does not replace its inputs. Its alignment check should be retained when modifying this workflow. Dataset download is required only when the local HDF5 file is missing.")
    heading("12.3 Review environment and remaining reproducibility gap", 2)
    versions = EVIDENCE["versions"]
    paragraph("Review package versions: " + "; ".join(f"{name} {value}" for name, value in versions.items()) + ". The base Python installation was not modified.")
    tree = EVIDENCE["models"]["decision_tree"]
    paragraph(f"All supplied metrics match the saved prediction rows. Fuzzy retraining reproduces scores to numerical precision and all classifications exactly. Tree retraining in the review environment selects threshold {tree['rerun_test']['threshold']:.10f} and disagrees with {tree['rerun_prediction_disagreements']:,} of the saved test classifications (rerun F1 {tree['rerun_test']['f1']:.3f}, saved F1 0.474). The original fitted tree and its environment manifest are absent, so the cause is not established. The report, curves and survey consistently retain the supplied run; retraining is not described as an exact reproduction.")
    p = paragraph("Dataset SHA-256: " + EVIDENCE["dataset_sha256"])
    for run in p.runs:
        run.font.size = Pt(8.2)

    page("13. References")
    reference(1, 'H. Hakkak et al., “Real-time Slip Detection and Force Control for Prosthetic Hands,” 2023 30th National and 8th International Iranian Conference on Biomedical Engineering (ICBME), 2023. DOI:', "https://doi.org/10.1109/ICBME61513.2023.10488531", "10.1109/ICBME61513.2023.10488531")
    paragraph("The decision-tree application was also checked against the first author’s project description: ").paragraph_format.space_after = Pt(3)
    p = paragraph()
    link(p, "Hediye Hakkak — project description", "https://sites.google.com/view/hediye-hakkak/projects/real-time-slip-detection-and-force-control-for-prosthetic-hand")
    reference(2, 'X. Hu et al., “Learning to detect slip through tactile estimation of the contact force field and its entropy properties,” Mechatronics, vol. 104, article 103258, 2024. DOI:', "https://doi.org/10.1016/j.mechatronics.2024.103258", "10.1016/j.mechatronics.2024.103258")
    reference(3, 'A. Alvanpour et al., “Comparative Analysis of Post Hoc Explainable Methods for Robotic Grasp Failure Prediction,” Electronics, vol. 14, no. 9, article 1868, 2025. DOI:', "https://doi.org/10.3390/electronics14091868", "10.3390/electronics14091868")
    reference(4, 'N. I. Glossas and N. A. Aspragathos, “Fuzzy logic grasp control using tactile sensors,” Mechatronics, vol. 11, no. 7, pp. 899–920, 2001. DOI:', "https://doi.org/10.1016/S0957-4158(00)00058-1", "10.1016/S0957-4158(00)00058-1")
    reference(5, 'R. Zenha, B. Denoun, C. Coppola and L. Jamone, “Tactile Slip Detection in the Wild Leveraging Distributed Sensing of both Normal and Shear Forces,” IEEE/RSJ International Conference on Intelligent Robots and Systems (IROS), 2021. DOI:', "https://doi.org/10.1109/IROS51168.2021.9636602", "10.1109/IROS51168.2021.9636602")
    reference(6, 'ARQ-CRISP, slip_detection_dataset_2021, public dataset repository and collection notes. Accessed 28 November 2026.', "https://github.com/ARQ-CRISP/slip_detection_dataset_2021", "Dataset repository and README")
    paragraph("Literature results motivate the method choice. Their accuracies and timings are not directly comparable with this report because they use different datasets, sensors, features, splits and hardware.")
    heading("Disclosure", 2)
    paragraph("AI assisted code review, reference checking, report drafting and document preparation. The team remains responsible for the submitted interpretation and for explaining the artifact and its limitations.")

    page("Appendix A. Complete human pilot record")
    paragraph("This table transcribes all 20 cases from the supplied anonymous response CSV in presentation order. S = Slip; N = No slip; ? = Not sure. Every confidence rating was 3/5. The screenshot displays only the first part of this table.")
    rows = EVIDENCE["survey_sessions"][0]["rows"]
    def label(value):
        return "?" if value == "" else "S" if int(value) else "N"
    table(["Case", "Sample index", "Reference", "Human", "Tree", "Fuzzy"], [
        (row["case_number"], row["sample_index"], label(row["true_slip"]),
         label(row["human_answer"]), label(row["decision_tree_prediction"]),
         label(row["mamdani_fuzzy_prediction"])) for row in rows
    ], [0.6, 1.35, 1.15, 1.15, 1.15, 1.15], size=10)
    paragraph("The full source CSV also records the normalized input indices, experiment identifier and anonymous session identifier. A sample index refers to the filtered, concatenated spool-of-solder feature array produced by load_experiments. It is not a universal sample identifier across different object selections or data versions.")
    paragraph("Human correct: cases 1, 3, 4, 5, 6, 7, 14 and 19 (8 total). Not sure: cases 2, 9 and 11. The tree is correct on 13 cases and the fuzzy detector on 10 cases when evaluated on all 20 reference labels.")

    doc.save(OUTPUT)
    print(OUTPUT)
    print(f"Tables: {len(doc.tables)}; images: {len(doc.inline_shapes)}")


if __name__ == "__main__":
    main()
