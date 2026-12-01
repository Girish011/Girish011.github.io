---
title: "Looking Carefully at the Knee MRI Data (EDA)"
description: "Studies, planes, expert label rates and audit plots"
project: rsna-knee
order: 2
---

*Written during the competition, before the results. [Post 04](/blog/rsna-knee/04-full-campaign/) tells how it turned out.*

This is Post 02 of the [RSNA Knee Imaging Playbook](/projects/rsna-knee/). [Post 01](/blog/rsna-knee/01-imaging-playbook/) explains the competition and the 12 findings.

**EDA** (exploratory data analysis) means looking carefully at the data before building a model. In this step I used only the public **CSV** tables (plain-text spreadsheets). I did not open the large DICOM image folders yet.

All numbers below come from `notebooks/01_data_audits.py`, run on local copies of `train.csv` and `train_series.csv`.

---

## What one exam looks like

One training row is not one picture. It is one **study**: one scanning visit for one knee, identified by `StudyInstanceUID`. Each study contains several **series** (scan sequences), and each series has:

- a plane (the direction the slices are cut in)
- flags for fluid-sensitive imaging and fat suppression

| Fact | Value from my audit |
|---|---|
| Training studies | 4,407 |
| Training series | 24,371 |
| Series per study | min 3, mean 5.53, max 14 |
| Studies with expert labels | 58 (1.32% of training) |

So a typical exam holds five to six scan sequences. A model that keeps only a small fixed crop of the exam throws most of the visit away.

---

## Planes

The **plane** is the direction the scanner slices the knee (see the diagram in Post 01):

- **Sagittal**: side view
- **Coronal**: front view
- **Axial**: top-down view

![Training series by plane](/images/rsna-knee/charts/eda_planes.svg)

| Plane | Series | Share of all series |
|---|---|---|
| Sagittal | 9,864 | 40.5% |
| Coronal | 8,609 | 35.3% |
| Axial | 5,898 | 24.2% |

More important than the mix: **every** training study has at least one sagittal, one coronal and one axial series (4,407 of 4,407 for each). So hard findings such as an ACL tear are not hard because the side view is missing.

---

## Fluid-sensitive and fat-suppression flags

Every series row carries two flags:

- **Fluid_Sensitive**: a sequence that makes fluid bright
- **Fat_Suppression**: a technique that darkens fat so other tissue is clearer

In the training table the two always appear together:

- both 0 on 10,361 series
- both 1 on 14,010 series
- never one without the other

So for modelling they are one combined flag in this dataset, not two independent switches.

---

## The 58 expert exams

Only **58** training studies have all 12 findings labelled by experts (about 1.32% of training). Every other study has empty label cells in `train.csv`, so its labels have to come from the report.

![Share of the 58 expert exams with each finding](/images/rsna-knee/charts/eda_gold_rates.svg)

The chart shows the positive rate: the share of the 58 exams in which each finding is present. For example:

- **Effusion** (extra joint fluid) is common.
- **ACL tear** is present in about **41%**.
- Rarer findings such as an **MCL** tear and fracture sit much lower.

That ACL rate is a warning. The hosts' notes suggest report-based ACL rates across all training exams are closer to 20%. The 58 are not a small copy of the average training exam, so I used them to rank models (macro AUC on all 58, "gold-58"), not to calibrate probabilities.

A reminder of the hosts' rule: borderline findings are graded **negative**.

---

## Training versus test

This post audited the **training** tables only.

| Split | What it contains |
|---|---|
| Training | Full `train.csv` and `train_series.csv`, with reports |
| Public test file | A tiny placeholder; not used here |
| Hidden test | About 1,300 exams: images and series information, **no reports** |

So any system that needs report text at test time cannot be submitted. Reports can only help build training labels.

I did not run language detection on the reports in this step. Post 01 describes the language mix; the label-building work comes up again in Post 04.

---

## What this means for the plan

1. **The exams are rich.** Every exam has all three planes and several series. A fixed cache of 3 series × 12 slices is a heavy downsample, not a full reading of the exam.
2. **ACL is not hard because the side view is missing.** Every training study has a sagittal series.
3. **Expert labels are rare and skewed.** Keep a strict keep-or-kill rule on gold-58 macro AUC, and do not tune small label edits to these 58 rows.
4. **The next lever is sampling.** [Post 03](/blog/rsna-knee/03-first-simple-models/) builds a first model and measures how much a thin sample of the exam can do.

---

## How to reproduce

```bash
# from the repo root, with pandas and matplotlib installed
python notebooks/01_data_audits.py
```

Outputs:

- `outputs/eda/step_a_summary.txt`
- `site/assets/eda_planes.png`
- `site/assets/eda_gold_rates.png`

The code is in the public repository: [RSNA_Knee_Abnormality_Detection_Model](https://github.com/Girish011/RSNA_Knee_Abnormality_Detection_Model).

---

## Attribution

Series: [Post 01: An Imaging Playbook for RSNA Knee Abnormality Detection](/blog/rsna-knee/01-imaging-playbook/) · next: [Post 03](/blog/rsna-knee/03-first-simple-models/).

Competition: [RSNA Knee Abnormality Detection](https://www.kaggle.com/competitions/rsna-knee-abnormality-detection).

Method habit (look before you model): [The Kaggle Grandmasters Playbook](https://developer.nvidia.com/blog/the-kaggle-grandmasters-playbook-7-battle-tested-modeling-techniques-for-tabular-data/).
