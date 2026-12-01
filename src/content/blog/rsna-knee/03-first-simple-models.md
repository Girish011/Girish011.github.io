---
title: "First Simple Models from Scratch"
description: "A from-scratch baseline, the ruler I measured it with, and a correction"
project: rsna-knee
order: 3
---

*Written during the competition, before the results. [Post 04](/blog/rsna-knee/04-full-campaign/) tells how it turned out.*

This is Post 03 of the [RSNA Knee Imaging Playbook](/projects/rsna-knee/). [Post 01](/blog/rsna-knee/01-imaging-playbook/) explains the competition and the 12 findings.

After [Post 02](/blog/rsna-knee/02-eda-problem-shape/) mapped the shape of the exams, I built a **greenfield** baseline: a new image pipeline written from scratch, not a restart of my earlier trials. The goal was not a leaderboard climb. It was a working loop from image cache to trained model to score, measured with an honest keep-or-kill ruler.

> **Correction.** The headline score below (0.728 on the 58 expert exams) was too high, as I found in mid-September. Some of the 58 expert exams were in the part of the data this model trained on, so it was partly graded on exams it had already seen. Scored properly, on predictions for exams each model had not trained on, the same recipe scored **0.614**, and three runs with different random seeds gave **0.592 ± 0.021**. The 0.592 figure is the one later posts use. The lessons in this post still hold; the score does not.

---

## What "simple" means here

Each study has several **series** (scan sequences) cut in different **planes**: sagittal (side), coronal (front) and axial (top-down).

My first model, `gf_baseline_v0`, keeps only a small fixed sample of each exam:

| Choice | Setting |
|---|---|
| Series | 1 sagittal + 1 coronal + 1 axial (fluid-sensitive preferred) |
| Slices per series | 12, taken near the centre |
| Image size | 224 × 224 pixels |
| Backbone | **DINOv2-S** (`dinov2_vits14`), frozen for all 5 epochs |
| Training labels | A temporary keyword-based label set (`weak_labels_v1.csv`) |
| Validation | Fold 0 only: 1,953 training and 496 validation studies with at least one label |
| Loss | Masked binary cross-entropy, `pos_weight = 1.0` |

**DINOv2** is a public image model pretrained by Meta. The **backbone** is the pretrained part of the network that turns each slice into features. **Frozen** means its weights stay fixed and only a small prediction head on top learns. That keeps the first run cheap and stable.

This sample is deliberately thin. Post 02 showed that every training study has all three planes and often five or more series. A 3 × 12 × 224 cache throws most of the exam away, on purpose, to measure a floor.

The config is `configs/gf_baseline_v0.yaml`. The image cache is the Kaggle Dataset `girishbose/rsna-knee-cache-gf-v0` (4,407 studies). Training ran in the Kaggle GPU notebook `girishbose/gf-baseline-v0-fold0` on an NVIDIA T4.

---

## Two scores, one ruler

| Yardstick | What it is | How I used it |
|---|---|---|
| Weak-label AUC | Macro AUC on the fold-0 validation studies, against the keyword labels | Smoke check only |
| Gold-58 AUC | Macro AUC on the 58 expert-labelled training studies | The keep-or-kill ruler, with a margin of 0.005 |

Keyword labels and expert labels measure different things. The keyword score can look tidy while the expert score, and later the public leaderboard, tell a harsher story. So I did not ship on the keyword score alone. I also planned not to submit to the public leaderboard until a model trained on all five folds beat this floor on predictions for exams it had not seen (**out-of-fold**, or OOF, predictions).

A rule I kept in view: the submitted notebook sees **images and series information only**. Reports can help build training labels, but must never be needed at test time.

---

## Results (fold 0)

The saved run (published as the Dataset `girishbose/rsna-knee-gf-v0-fold0`):

| Metric | Value |
|---|---|
| Best weak-label macro AUC | **0.718** (epoch 4) |
| Gold-58 macro AUC | **0.728** (too high: see the correction above) |
| Findings with expert labels | all 12 |

Weak-label AUC by epoch: 0.657 → 0.677 → 0.710 → 0.713 → **0.718**.

An earlier interactive session reached a weak-label AUC of about 0.742, but its weights were not saved: Kaggle's working folder does not survive a new session. The two runs also used different random seeds, so the gap between them is not a clean comparison.

![Gold AUC per finding for gf_baseline_v0, fold 0](/images/rsna-knee/charts/gf_v0_gold58_per_label.svg)

| Finding | Gold AUC |
|---|---|
| Effusion | 0.903 |
| Medial OA | 0.870 |
| Synovitis | 0.792 |
| PF OA | 0.786 |
| Lateral OA | 0.758 |
| Fracture | 0.731 |
| Baker's cyst | 0.696 |
| Medial meniscus | 0.695 |
| Lateral meniscus | 0.665 |
| ACL | 0.654 |
| Contusion | 0.628 |
| MCL | 0.560 |

These per-finding values share the same optimism as the headline score, but the order is still informative. Fluid and arthritis findings already rank well. Ligament and injury findings (MCL, contusion, ACL) sit near the bottom. That fits the Post 02 result that hard findings are not missing a plane: the thin sample is the likelier bottleneck.

---

## What this run showed

1. **The loop works end to end.** Series selection, resized cache, frozen DINOv2 with a small head, a keyword smoke check and a gold-58 score, with every artefact published as a Kaggle Dataset.
2. **A tiny exam sample beats chance on the expert labels,** but by less than it first appeared (0.592, not 0.728). The public leaders sat near 0.94.
3. **Check what the ruler has seen.** The 0.728 came from scoring a model on expert exams that were partly in its own training data. Only out-of-fold predictions give an honest gold-58 score.
4. **Save it or it did not happen.** A peak in an interactive session that was never saved is an anecdote.

What it did **not** show: that 3 × 12 × 224 is enough, that a frozen small backbone is the final choice, that the keyword labels are the final teacher, or that fold 0 alone predicts the public leaderboard.

---

## What I planned next

Two directions from here:

1. **See more of the scan:** more series, more slices, higher resolution, and a careful unfreeze, aimed at ACL, MCL and contusion.
2. **Run all five folds** of the same recipe to get an honest out-of-fold gold-58 score before any public submission.

Post 04 tells what happened: the volume changes did not help, the honest score was 0.592, and in late September I changed course.

---

## Artefacts

| Item | Name or path |
|---|---|
| Config | `configs/gf_baseline_v0.yaml` |
| Image cache | `girishbose/rsna-knee-cache-gf-v0` |
| Code and label metadata | `girishbose/rsna-knee-gf-v0-meta` |
| Fold-0 checkpoint and gold scores | `girishbose/rsna-knee-gf-v0-fold0` |
| Training and scoring notebook | `girishbose/gf-baseline-v0-fold0` |

The code is in the public repository: [RSNA_Knee_Abnormality_Detection_Model](https://github.com/Girish011/RSNA_Knee_Abnormality_Detection_Model).

---

## Attribution

Series: [Post 01](/blog/rsna-knee/01-imaging-playbook/) · [Post 02](/blog/rsna-knee/02-eda-problem-shape/) · next: [Post 04](/blog/rsna-knee/04-full-campaign/).

Competition: [RSNA Knee Abnormality Detection](https://www.kaggle.com/competitions/rsna-knee-abnormality-detection).

Backbone: [DINOv2](https://github.com/facebookresearch/dinov2) (Meta; public weights).

Method habit (local score before scoreboard): [The Kaggle Grandmasters Playbook](https://developer.nvidia.com/blog/the-kaggle-grandmasters-playbook-7-battle-tested-modeling-techniques-for-tabular-data/).
