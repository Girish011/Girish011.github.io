---
title: "An Imaging Playbook for RSNA Knee Abnormality Detection"
description: "The problem, the rules, what had already failed, and my starting plan"
project: rsna-knee
order: 1
---

*I wrote Posts 01 to 03 during the competition, before any results were in, so they describe plans. [Post 04](/blog/rsna-knee/04-full-campaign/) tells how the campaign actually turned out.*

This series is about my entry to [RSNA Knee Abnormality Detection](https://www.kaggle.com/competitions/rsna-knee-abnormality-detection), a Kaggle competition that ran from August to October 2026. I did the work myself, with AI coding assistants writing much of the code. Where an assistant or my automated search loop made a decision rather than me, I say so.

**RSNA** is the Radiological Society of North America. The competition asks for a program that finds problems in knee **MRI** scans (magnetic resonance imaging: detailed hospital scans of bone and soft tissue). It is a **code competition**: you submit a program that Kaggle runs on hidden scans, not a file of answers.

I borrowed my way of working from two NVIDIA write-ups:

- [The Kaggle Grandmasters Playbook: 7 Battle-Tested Modeling Techniques for Tabular Data](https://developer.nvidia.com/blog/the-kaggle-grandmasters-playbook-7-battle-tested-modeling-techniques-for-tabular-data/)
- [Winning a Kaggle Competition with Generative AI-Assisted Coding](https://developer.nvidia.com/blog/winning-a-kaggle-competition-with-generative-ai-assisted-coding/)

What I kept from them: try ideas quickly, trust a careful local score before the public scoreboard, use coding assistants to move faster, and save every experiment's predictions. What I left out: the recipes built for tables of rows and columns. A knee exam is a stack of 3D scans, not one row of a spreadsheet.

I started this series from scratch. My earlier trial runs on this competition serve only as a list of what had already failed.

---

## What the problem is

**The job:** look at one knee MRI **exam** (one scanning visit for one knee) and output **12 numbers** between 0 and 1. Each number says how likely one finding is to be present.

### The 12 findings

| Finding | What it means |
|---|---|
| ACL tear | A torn anterior cruciate ligament, the ligament in the middle of the knee that stops the shin bone sliding forward |
| MCL tear | A torn medial collateral ligament, on the inner side of the knee |
| Medial meniscus tear | A tear in the C-shaped cartilage cushion on the inner side |
| Lateral meniscus tear | The same, on the outer side |
| Medial OA | Osteoarthritis (wear of the joint cartilage) between the thigh and shin bones, inner side |
| Lateral OA | The same, outer side |
| PF OA | Patellofemoral osteoarthritis: wear between the kneecap and the thigh bone |
| Effusion | Extra fluid inside the joint |
| Synovitis | Inflammation of the joint's lining |
| Baker's cyst | A fluid-filled pocket at the back of the knee |
| Bone contusion | A bone bruise |
| Fracture | A broken bone |

**The score:** **macro AUC**. AUC (area under the ROC curve) measures how well the model ranks exams that have a finding above exams that do not. 1.0 is a perfect ranking and 0.5 is guessing. **Macro** means Kaggle computes the AUC for each of the 12 findings separately and averages them, so a model that is excellent on effusion but useless on ACL tears is still pulled down.

### The data

| Piece | In plain terms |
|---|---|
| Training exams | About 4,400 visits (`train.csv`) |
| Expert-checked exams | Only 58 visits have all 12 findings labelled by experts (about 1.3%) |
| Hidden test exams | About 1,300 (the public test file is almost empty) |
| Raw scans | Hundreds of gigabytes of **DICOM** files, the hospital image format |
| Scan sequences per exam | About 5.5 on average, from 3 to 14 |

One exam is not one picture. It holds several **series** (scan sequences), each a stack of 2D slices cut in one direction, or **plane**. Some series are fluid-sensitive or fat-suppressed, which makes fluid or soft tissue stand out.

![The three planes an MRI series can be cut in](/images/rsna-knee/knee-planes.svg)

*A schematic of the three planes. Each series is a stack of parallel slices in one plane. A typical exam has all three, often with more than one series per plane.*

Training exams come with the written radiology report, in one of several languages. For all but the 58 expert exams, the 12 label columns are empty. Test exams come with images and series information only, **no reports**. So report text can help build training labels, but the final program must work from the images alone.

---

## The two-exams problem

Most failed ideas in this competition come from training for one exam and being graded on another:

- **What you train on:** imperfect labels pulled out of radiology reports written in many languages, plus the 58 expert exams.
- **What Kaggle grades:** expert radiologists' readings of the **images** of the hidden test exams.

![How training labels and test grades are made differently](/images/rsna-knee/two-exams.svg)

*Training labels come from what a report says; test grades come from what experts see in the images. Reports miss mild disease and use different thresholds, so a model can fit the reports well and still be graded harshly.*

You never directly optimise the thing the scoreboard measures, so choosing how to measure progress matters as much as choosing a model.

| Yardstick | How I planned to use it |
|---|---|
| AUC on report-derived ("weak") labels | A quick smoke check only; it usually looks better than the public scoreboard |
| Macro AUC on all 58 expert exams ("gold-58") | The main keep-or-kill score. Single findings are noisy at this size, so use the average of all 12 |
| Public **leaderboard** | A reality check only; small score changes there are often noise |
| Top of the leaderboard (about 0.94 when I started) | The gap to close |

From my earlier trials: report-label scores sat about 0.07 above the public leaderboard, and the gold-58 score about 0.02 above it. These were rough offsets between yardsticks, not a claim about where a new system would land.

Two more details from the competition hosts. Borderline findings ("possible", "cannot exclude") are graded **negative**, because the hosts prefer fewer false alarms. And the 58 expert exams are not a small copy of the training set: ACL tears, for example, are far more common among the 58 than in the reports. So I used the 58 only to rank models, never to set probability cut-offs, and I required a clear margin before calling a change a win.

---

## Rules that shaped the design

**Nine hours, no internet.** The submitted notebook must finish within 9 hours on Kaggle's machines with the internet switched off. A hand-made answer file is rejected.

**Two finals.** One leaderboard ranks accuracy (macro AUC). A second, the **efficiency** board, ranks good-enough accuracy combined with run time.

**Paid language models are allowed for training labels.** An **LLM** is a large language model, a text AI such as a chat model. The hosts said you may send training report text to a commercial LLM service to help build labels, as long as the service follows section **2.6.b (External Data and Tools)** of the [Competition Rules](https://www.kaggle.com/competitions/rsna-knee-abnormality-detection/rules): it must be reasonably available to everyone and not expensive. That is not, by itself, forbidden private sharing of competition data. Calling such a service from the submitted notebook is impossible anyway: there is no internet, and test exams have no reports.

**KneeCoT is banned.** [KneeCoT](https://huggingface.co/datasets/YiHui0124/KneeCoT) is an outside knee dataset on Hugging Face. Access is gated: users must sign an ethics agreement with the hospital that owns the data, and the licence (CC BY-NC 4.0) forbids commercial use. The hosts ruled it out because that agreement favours people who can get institutional approval, which breaks the rule that outside data must be equally accessible. I did not train on KneeCoT or copy anything from it.

---

## Reports in many languages

Reports appear in French (many), Turkish (about 600), Spanish, German, Greek (about 320), Dutch and English. Negation is not always English-shaped. In Turkish the denial often comes after the noun: "efüzyon izlenmedi" means roughly "effusion not seen". A tool that only searches for English keywords misses a lot.

The point for now is simple: the "teacher" that turns reports into labels has to read many languages, and it will make mistakes.

---

## Two habits from the playbook

The Grandmasters Playbook rests on two habits. For this competition they meant:

**Try ideas fast.** The full image set does not fit on a normal laptop. I kept small tables locally and decoded images, trained and submitted on Kaggle, within its weekly **GPU** limit (a GPU is the graphics chip used to train deep models quickly) and its session caps. Speed meant three things: an image cache that is cheap to rebuild, submission code that opens known folders instead of searching the whole scan tree, and coding assistants writing the boilerplate so I could spend my time on scoring rules and kill decisions.

**Validate carefully.** Match the yardstick to what the competition grades. My rules:

- Keep or kill a change on gold-58 macro AUC, and only for a gain of at least **0.005**.
- Never ship a change on report-label scores alone.
- Never reverse a decision because one finding jumped on only 58 exams.
- Use the public leaderboard to confirm a choice, not to make it.

---

## A four-step workflow with assistants

Chris Deotte's post on AI-assisted coding describes a four-step loop in which software assistants write code and a person steers. For knee MRI:

1. **Explore the data.** How many exams and series? Which planes? What is missing at test time? Where do reports disagree with the experts? Do hospitals and scanners differ?
2. **Build a baseline.** Train a first full pipeline, usually with **k-fold** validation: split the data into k parts and hold one part out each time. Save the **out-of-fold** predictions (predictions on the part each model did not train on) and the test predictions under clear file names. Print the score for every fold.
3. **Improve.** Change one thing per run: how much of the scan to load, how to combine slices, which labels to trust, or the loss. Keep the winners and write down the losers.
4. **Combine.** Blend models only after one model is strong on its own, and only if the blend still fits in 9 hours.

The assistants make coding faster. The yardsticks decide what stays. Every run leaves its prediction files behind, failures included.

---

## What had already failed

My earlier trials on this competition produced a clear "do not repeat" list:

| What I tried | What happened, and the rule I took from it |
|---|---|
| Unfreezing the whole pretrained image model ("backbone") | The expert score collapsed → keep the backbone frozen by default; unfreeze only in a careful, gated trial |
| Loading more series and more slices without a plan | The score got worse than with a thinner cache → more pixels without a plan is not a plan |
| Fine-tuning only the last layer on the 58 expert exams | No lasting gain → 58 exams are too few to be the main training set |
| Using a public outside knee MRI set (KneeMRI) as a yardstick or as extra training data | Near chance on ACL, because of different hospitals and scan layouts → outside MRI is not a stand-in yardstick |
| Clever per-plane routing plus class weights | The expert score fell, and MCL got worse → any routing must prove itself on the same yardstick |
| Endless small label edits without a quality gate | Wrong fills hurt the ligament labels → build one fair report-to-label teacher, check it on the 58 experts, then lock it |
| A thin fixed cache of 3 series × 12 slices × 224 pixels | Stuck far below the leaders → the gap is how much of the MRI the model actually sees |
| Several models decoding images on the **CPU** (the ordinary processor, much slower for this) | Ran out of time on the full hidden test → submission speed is a hard requirement from day one |

The leaders sat near 0.94 on the public leaderboard. Thin, frozen image models trained on noisy report labels had sat in the high 0.60s. I read that gap as mostly an image problem: once the labels were locked, the model needed to see more of the scan.

---

## My starting plan

Given that list, I bet on a different design:

1. **Lock a fair label teacher.** During training only, use an affordable public LLM service (or a public local model) under rule 2.6.b to turn reports into labels. Check its quality once on the 58 experts, record which service it was so anyone could afford the same path, then lock it.
2. **Make the images the main product.** Stop using one thin, uniform crop of the exam. Sample more side-view slices for ligaments and menisci, and enough front and top-down views for arthritis, fluid and bone. Decode each scan once, and leave time in the budget before any multi-model blend.
3. **One strong model before any blend.** The model should see the slices in order (attention over slices, or short video-like stacks). Clear a high gold-58 bar with one model before blending folds or views.
4. **Build the fast model at the same time.** Same cache, same labels, a smaller model for the efficiency final, not an afterthought.
5. **Treat submission as part of the design.** Use known DICOM folders, decode once on the GPU, and time the run on more than three placeholder exams. At test time the program gets images and series information only.

---

## How the series is laid out

| Post | What it covers |
|---|---|
| 01 (this post) | The problem, the rules, what had failed, and the plan |
| [02](/blog/rsna-knee/02-eda-problem-shape/) | A careful look at the exam tables: planes, series and the 58 expert exams |
| [03](/blog/rsna-knee/03-first-simple-models/) | My first from-scratch model and how I measured it |
| [04](/blog/rsna-knee/04-full-campaign/) | The whole campaign, every phase, and where the time and money went |
| [05](/blog/rsna-knee/05-winning-solutions/) | How the winning teams did it, and what I would do differently |
| [06](/blog/rsna-knee/06-agent-search-loop/) | The automated search loop I built, and why it did not help more |

The plan above did not survive contact with the data. Post 04 explains where it changed and why.

The code and posts are in one public repository: [RSNA_Knee_Abnormality_Detection_Model](https://github.com/Girish011/RSNA_Knee_Abnormality_Detection_Model).

---

## Attribution

Method sources:

- [Grandmasters Playbook](https://developer.nvidia.com/blog/the-kaggle-grandmasters-playbook-7-battle-tested-modeling-techniques-for-tabular-data/) (Onodera, Viel, Titericz, Deotte)
- [Winning with Generative AI-Assisted Coding](https://developer.nvidia.com/blog/winning-a-kaggle-competition-with-generative-ai-assisted-coding/) (Deotte)

Competition: [RSNA Knee Abnormality Detection](https://www.kaggle.com/competitions/rsna-knee-abnormality-detection). Rules: [Competition Rules](https://www.kaggle.com/competitions/rsna-knee-abnormality-detection/rules) section 2.6.b (external data and tools), including the hosts' notes on commercial LLMs for training-time report work and on banning KneeCoT.

Numbers from my earlier trials are history used for the redesign, not leaderboard results of this series.
