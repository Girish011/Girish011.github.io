---
title: "How the Winners Did It, and What to Learn"
description: "LLM image-read labels, knee localisation, 2.5D MIL, ten lessons"
project: rsna-knee
order: 5
---

This is Post 05 of the [RSNA Knee Imaging Playbook](/projects/rsna-knee/). [Post 04](/blog/rsna-knee/04-full-campaign/) covered my own campaign (private 0.942, rank 1,336 of 6,425). This post summarises the top teams' published write-ups and compares them with what I did. Every number here comes from the authors' own posts on the competition forum, linked at the end.

---

## The top of the leaderboard

| Place | Write-up by | Public | Private | One-line summary |
|---|---|---:|---:|---|
| 1st | Team Kangaroo (tascj0, liushuzhi) | 0.969 | **0.960** | LLM agents labelled findings, regions and lesion boxes; a ConvNeXt that pools features inside each box |
| 2nd | azamat1ch | 0.969 | **0.960** | An LLM read every slice; six 2.5D MIL models; a fixed-weight rank blend |
| 3rd | Zhihong Li (DataTech, ShanghaiTech) | 0.968 | 0.959 | Image-reading LLM labels; supervision from the OAI dataset; 36 checkpoints |
| 4th | Ilya Kolb | 0.967 | 0.958 | ChatGPT Pro read rendered MRI pages; a CoAtNet-2 MIL model |
| 5th | Rashmi B | 0.969 | 0.958 | Calibrated labels and bone-segmentation crops; EfficientNetV2-M and ConvNeXt-B |
| 6th | CentralyDS | 0.969 | 0.958 | Keypoints defining a knee coordinate frame; 70 mm tiles; a noisy student on 18,500 external knees |
| 7th | BarryZhou (solo) | 0.970 | 0.957 | Three LLM image reads plus a model teacher; one architecture, no external data |
| 14th | solo, also 2nd on the efficiency board | 0.968 | 0.956 | One network finds the knee; report labels only |

The gold-medal line was 0.954 private. The 0.958 public notebooks that most teams forked, including me, finished at 0.941 to 0.942.

![Public to private scores](/images/rsna-knee/charts/public_vs_private.svg)

*The medal lines are private-leaderboard values. The winners' models lost 0.009 to 0.013 between the two leaderboards. The shared public stack lost 0.016.*

A few terms used below. **2.5D** means a 2D image model that reads three neighbouring slices at once, as if they were the three colour channels of a photo. **MIL** (multiple-instance learning) means the model scores many pieces of an exam and learns which pieces matter for each finding. An **ROI** (region of interest) is a box around the part of the image that matters.

---

## 1. They treated it as a labelling competition

Every top write-up says the same thing in its first paragraph. Only 58 training studies had expert labels. The other 4,349 had reports, and the hidden test was graded by radiologists **from the images**. Reports miss mild disease and use different thresholds. On the 58 expert studies the experts marked 240 positives where the reports stated 154; for PF OA it was 21 against 2 (2nd place).

So the winners built new training labels by having an **LLM look at the MRI**, not just read the report.

![Label quality ladder](/images/rsna-knee/charts/label_quality_ladder.svg)

*Training-label quality on the 58 expert studies, as each team reported it. These scores are optimistic because teams also tuned on the 58, but the order is consistent across teams.*

How the best label pipelines worked:

- **Agentic reading.** One unattended agent session per study. The workspace held the report, the competition's own finding definitions, overview sheets of every series, and two tools: `view_slices` (crop, zoom and adjust the contrast of chosen slices) and `compare_location` (map a point to another series using the scan geometry). A median study took about 2.5 minutes and 15 images (1st place).
- **Definitions first, evidence before the number.** For each finding the agent quoted the report, cited the image evidence by series and slice, and only then gave a probability. A report that says nothing about a finding is not a negative; "mild" is not "high-grade".
- **The report as an untrusted colleague.** 2nd place told the reader to treat the report as a read "with known gaps". 7th place's best prompt framed the report as a draft that may contain errors.
- **Every slice, not a sample.** 2nd place's first pilot showed the model 44 of 134 slices and concluded that images did not help. With every slice (about 277 images per study), label quality rose from 0.899 to 0.942.
- **Score labels like models.** Teams judged each label version on the 58 by AUC, and 1st place also by log loss and the count of confident errors.

Then they **fixed and mixed** the labels:

- **Calibration.** The LLM was over-confident, so 1st place shrank its probabilities with a temperature fitted on the expert studies (p' = σ(0.77 · logit p)). 5th place found that hedged "yes" labels near 0.75 were right only 38% of the time.
- **Per-finding rules from the 58.** For example, PF OA studies the reader called "unclear" were all positive for the experts, so they got a floor of 0.8 (2nd place; 6th place used a similar PF OA floor).
- **Per-hospital corrections.** Some hospitals write "synovitis" whenever there is fluid; others never use the word. 7th place shifted each hospital's Synovitis labels to match its image-based effusion rate.
- **Teacher mixing.** Out-of-fold predictions of earlier image models were blended back into the labels (a 0.3 to 0.6 share), mapped by rank so the share of positives did not change.

**How much it was worth.** 4th place trained the same network, on the same data, with the same seed, changing only the labels: public/private went from 0.941/0.925 to **0.960/0.952**. For 5th place, better labels were the largest single step (+0.008 private). My own models alone scored 0.928 to 0.939 on report labels, close to 4th place's "before" number.

---

## 2. They found the knee before classifying it

The second most common idea was localisation: find the knee and its parts, then look closely.

- **Knee side.** Left knees were mirrored so every knee looks the same way round. The side came from the DICOM tags where available and from a small classifier elsewhere (99.3% held-out accuracy). 2nd and 4th place both did this.
- **Where to look.** 1st place had LLM agents draw 3D boxes around each finding's region on 751 studies, trained a detector on them, and pooled features only inside each finding's box. 5th place trained a bone-segmentation network (nnU-Net, started from the public TotalSegmentator model) and cut crops of the joint, its compartments and the kneecap joint. 6th place predicted five anatomical landmarks and resampled every series to 0.3125 mm per pixel around the joint. 2nd place cut three close-ups around the knee centre, and 4th place placed its crop specialists from the scan geometry.
- **Resolution where it matters.** An 80 mm crop at 384 px is about 0.21 mm per pixel, against 0.39 mm for a 150 mm full field of view.

Measured gains: anatomy-guided crops gave 5th place +0.003 private; box pooling, a 112 mm crop and in-box attention gave 1st place +0.008 on gold-58.

---

## 3. Simple 2.5D models with per-finding attention

The architectures were similar across the top 10:

- A **2D backbone** (ConvNeXt-T/S/B, EfficientNetV2-S/M, CoAtNet, MaxViT) reads windows of three neighbouring slices.
- An **attention MIL head** pools the windows of each series, then the series of each study, with **separate attention for each finding**. Several teams used one learned query per finding.
- Standard training: binary cross-entropy on soft (probability) labels, the AdamW optimiser, averaged weights (EMA or SWA), 20 to 25 epochs.
- **Training-only extras** that cost nothing at test time, such as a lesion-box head and a head that predicts the report's text embedding (1st place).

Single models reached **0.964 to 0.969 public**. The 1st-place efficiency entry, one ConvNeXt-T, scored 0.964/0.954 in about four minutes. The choice of backbone mattered much less than labels and inputs. 2nd place found one input bug, reading 4 slices per series instead of 15, that was worth +0.033 on gold-58, more than most model changes.

---

## 4. External data helped, but less than labels

- **OAI** (the Osteoarthritis Initiative, a large public knee study with expert MOAKS grades): used by 2nd (a PF OA cartilage head), 3rd, 5th (pretraining, +0.001), 6th and 9th place.
- **fastMRI / fastMRI+** (public knee MRI datasets): pretraining and the side classifier (2nd), and two noisy-student rounds on about 18,500 external knees (6th, +0.003 public).
- **7th place used no external data** and still finished 7th.

My own external-data test (KneeMRI as an ACL ruler) failed because the scans were too different. The teams that gained used external data for **pretraining or one specialist head**, not as a ruler or as direct training data.

---

## 5. Small, diverse ensembles with fixed weights

- 2nd place: four core models plus two specialists at a 0.20 share on their own findings. **Tuned blend weights lost 0.002 to 0.007** to fixed weights on held-out studies. A member that scored 0.959 public alone added nothing, because it resembled the others.
- 5th place: the final ensemble tied the best single model on private (0.958).
- 7th place: a rank mean of four models; the single ConvNeXt-S was as good on private.
- 14th place: 15 models equalled 60 models on private.

Rank-averaging per finding was standard, because AUC only reads order. Specialists helped at about 0.20 weight, and only when they were strong and different.

---

## 6. Validation they could trust

- **Gold-58 moves by about ±0.02 by chance.** 2nd place tuned on 24 of the 58 and kept 34 untouched for checking.
- **Folds grouped by hospital.** Scanner settings reveal the hospital. 5th place grouped studies into 20 hospital-like clusters; a model scored 0.019 higher locally when a study's hospital was in training, but not higher on the experts.
- **A local score checked against the leaderboard.** 6th place built a proxy AUC from pairs of studies from the same scanner, weighted by label confidence; over 61 submissions it tracked the public leaderboard with a rank correlation of 0.94. 1st place chose its local metric after comparing it with 20 to 30 leaderboard scores.
- **Public and private agreed for real models.** For 2nd place's submissions above 0.955 public, the two leaderboards ranked them the same way (rank correlation 0.977), and their chosen final was also their best private score.

---

## 7. Engineering inside 9 hours on two T4 GPUs

- Decode each study and place the crops **once**, then run every model on the shared input (this saved 5th place about 42% of GPU time).
- One worker process per GPU, half-precision arithmetic, and in the fastest entries TensorRT and C++ DICOM reading.
- A **time budget per stage**, with the stage dropped if it overruns.
- Kaggle's disk read speed varied from about 30 MB/s to over 500 MB/s. 1st place submitted its efficiency entry close to the deadline, when the platform was quiet.

---

## 8. AI agents as labellers and as engineers

Two different uses of AI separated the top teams:

1. **Frontier LLM agents as image labellers** for the training set (GPT-6 Astra, GPT-6.1 Sol, ChatGPT Pro, Claude Opus 5.5). The hosts allowed commercial LLM services for building training data (forum thread 733965). Nothing at test time used an LLM.
2. **Coding agents as research assistants.** 1st place describes asking Claude Opus 5.5 to propose ways to use the box annotations and to run the experiments, and says most of its model gains came from that. Its label protocol was refined with Codex against the expert studies, and a "trained guide" (the agent writes reading notes from expert cases) cut confident errors from 35 to 19.

---

## My approach against theirs

| Area | Winners | Me |
|---|---|---|
| Training labels | LLM agents read every slice and the report; calibrated; mixed with model teachers (gold-58 ≈ 0.94 to 0.956) | Public LLM report labels (0.870); an image-reader pilot on 2 studies, parked on cost |
| Localisation | Side classifier; region detector, bone segmentation or landmarks; crops at about 0.2 to 0.3 mm per pixel | The public slice picker; compartment crops only for the late specialists |
| Model | 2.5D MIL with per-finding attention; single models 0.964 to 0.969 | CoAtNet and ConvNeXt-S; my models 0.928 to 0.939 alone |
| Ensemble | 4 to 6 strong, diverse members, fixed weights | My models inside a public stack, at about 0.25 of the weight |
| Validation | Split gold-58, hospital-grouped folds, local scores checked against the leaderboard | Gold-58 (too noisy), then column and reversal probes |
| Order of work | Labels first, models after | Models first, labels in small steps |

---

## Ten things to learn

1. **Find out what the test labels are made of, and build training labels that match.** Here the test was graded from images and the training data had reports. The gap between the two was the competition.
2. **Measure label quality directly,** on whatever expert set exists, with AUC, log loss and confident errors, before training on a new label set.
3. **Spend early on the expensive idea if it targets the real bottleneck.** My $60 image-reading test was the right experiment; parking it cost more than any GPU bill.
4. **Give a reader every slice and the tools to look again.** Sampled slices led one team to conclude that images did not help; full access reversed it.
5. **Localise the anatomy, then zoom.** Side, box or landmarks, then crops at higher resolution. At least five of the top six teams (1st, 2nd, 4th, 5th and 6th) did a version of this.
6. **Keep the model simple** and change one thing at a time. A 2.5D CNN with per-finding attention was enough to win.
7. **Do not build on a stack everyone else has.** A shared public notebook ties on both leaderboards. Build an independent model that is strong on its own first, and blend after.
8. **Fix blend weights by rule.** Tuned weights over-fit a small check set.
9. **Check your local ruler against the leaderboard,** then trust it. My column probes were the right idea; I found them too late.
10. **Budget the 9 hours from day one.** Shared preprocessing, per-stage time guards and a fallback output.

---

## Sources

Write-ups on the competition forum (all retrieved 5 November 2026):

- [1st place (tascj0)](https://www.kaggle.com/competitions/rsna-knee-abnormality-detection/discussion/752468) and [1st place (liushuzhi)](https://www.kaggle.com/competitions/rsna-knee-abnormality-detection/discussion/752474)
- [2nd place](https://www.kaggle.com/competitions/rsna-knee-abnormality-detection/discussion/752370)
- [3rd place](https://www.kaggle.com/competitions/rsna-knee-abnormality-detection/discussion/752510)
- [4th place](https://www.kaggle.com/competitions/rsna-knee-abnormality-detection/discussion/755401)
- [5th place](https://www.kaggle.com/competitions/rsna-knee-abnormality-detection/discussion/752190)
- [6th place](https://www.kaggle.com/competitions/rsna-knee-abnormality-detection/discussion/753159)
- [7th place](https://www.kaggle.com/competitions/rsna-knee-abnormality-detection/discussion/752217)
- [9th place](https://www.kaggle.com/competitions/rsna-knee-abnormality-detection/discussion/753754)
- [14th place and 2nd efficiency](https://www.kaggle.com/competitions/rsna-knee-abnormality-detection/discussion/754729)
- [Efficiency track 3rd place](https://www.kaggle.com/competitions/rsna-knee-abnormality-detection/discussion/754458)
- [Host ruling on commercial LLM services](https://www.kaggle.com/competitions/rsna-knee-abnormality-detection/discussion/733965)

Series: [Post 01](/blog/rsna-knee/01-imaging-playbook/) · [Post 02](/blog/rsna-knee/02-eda-problem-shape/) · [Post 03](/blog/rsna-knee/03-first-simple-models/) · [Post 04](/blog/rsna-knee/04-full-campaign/) · next: [Post 06](/blog/rsna-knee/06-agent-search-loop/).
