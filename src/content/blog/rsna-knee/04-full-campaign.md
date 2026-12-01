---
title: "The Full Campaign: What I Built and What the Leaderboard Said"
description: "96 submissions, about $300, private 0.942 (rank 1,336 of 6,425): what worked and what did not"
project: rsna-knee
order: 4
---

This is Post 04 of the [RSNA Knee Imaging Playbook](/projects/rsna-knee/). Posts 01 to 03 were written during the competition and describe plans. This post looks back on the whole campaign after it closed on 22 October 2026: what I built, what each step scored, and where the time and money went. [Post 05](/blog/rsna-knee/05-winning-solutions/) compares it with the winning solutions, and [Post 06](/blog/rsna-knee/06-agent-search-loop/) covers the automated search loop in detail.

**Final result:** private leaderboard **0.942** macro AUC, rank **1,336 of 6,425** teams. No medal. The bronze line was also 0.942, but it fell inside a tie of 1,322 teams that had all submitted copies of the same public notebooks, and Kaggle orders tied teams by submission time.

---

## Words used in this post

| Term | Meaning |
|---|---|
| Public / private leaderboard | Kaggle scores every submission on two parts of the hidden test set. The public score is shown during the competition; the private score decides the final ranking and is revealed at the end |
| Gold-58 | Macro AUC on the 58 training exams that experts labelled, my main local ruler |
| Public notebook | A competitor's solution shared on Kaggle for anyone to copy |
| Fork | A copy of a public notebook, submitted as is or with changes |
| Stack | A notebook that combines the predictions of several models into one |
| Rank blend | Combining models by averaging, for each finding, the rank order each model gives the test exams, with a weight per model. AUC only reads order, so ranks are enough |
| Fold-0 proxy | Macro AUC on one fixed fifth of the training data ("fold 0"), against report-derived labels |
| Warm start | Starting training from someone else's trained weights instead of from general pretrained ones |
| Pod | A rented GPU machine on RunPod, a cloud GPU service |
| Probe | A deliberately altered submission used to measure one thing on the leaderboard (explained under Phase 5) |
| CoAtNet, ConvNeXt, DINOv2 | Families of image models. All three come pretrained on everyday photos and are then trained on the MRI slices |

---

## The short version

| Phase | Dates | Best public score | What decided it |
|---|---|---|---|
| Greenfield models, keyword labels | Aug to 22 Sep | none submitted (gold-58 ≈ 0.59) | a thin sample of each exam, weak labels, a noisy ruler |
| My own CoAtNet on the public slice layout | 23 to 28 Sep | 0.920 | public LLM report labels and an 80-slice input |
| A public stack with my models added | 29 Sep to 8 Oct | 0.945 | the public stack (0.943 alone); my models added 0.001 to 0.002 |
| Forks of new public notebooks | 9 to 17 Oct | 0.950 → 0.958 | other people's new models |
| Specialists for the weak findings | 12 to 22 Oct | 0.958 (no change) | gains too small to see at three decimals |
| Private leaderboard | 23 Oct | **0.942** | the same as every copy of the public notebooks |

![My submissions over time](/images/rsna-knee/charts/campaign_timeline.svg)

*Every scored submission at 0.90 or above. Probes that blank or reverse a column on purpose are left out. Blue dots are my own models with no public notebook inside; orange dots contain a public notebook.*

My own models alone never scored above **0.939** on the public leaderboard. The winners' single models scored **0.964 to 0.969**. Post 05 shows that most of that gap came from one thing: the quality of the training labels.

---

## Phase 1: greenfield models (August to 22 September)

Posts 01 to 03 describe this phase. In summary:

- **Model:** a frozen DINOv2 on a thin cache of 3 series × 12 slices × 224 px per study.
- **Labels:** keyword rules over the multilingual reports, later filled in by a constrained Qwen LLM (an open language model).
- **Ruler:** gold-58.

What I learned:

1. **The ruler was too noisy for my comparisons.** Post 03's first score of 0.728 had been inflated by expert exams in the training split. Scored honestly, three seeds of the same recipe gave **0.592 ± 0.021**. A difference of 0.005 between two recipes was noise, so I set the keep margin from measured seed noise and banned single-seed comparisons.
2. **Single-finding scores are noise at n = 58.** Two label sets with identical ACL labels gave ACL AUCs of 0.770 and 0.596.
3. **Most "obvious" upgrades failed on the honest ruler:** unfreezing the backbone (a collapse of −0.114), 24 slices instead of 12, 336 px instead of 224, more series, fine-tuning on the experts only, and an external knee MRI set (KneeMRI: ACL AUC 0.53, close to chance, because its hospitals and scanners differ).
4. **Small label edits had stopped paying.** Dropping the LLM's coin-flip fills for ACL and MCL helped once (+0.024 on 46 expert exams). After that, label variants were tied within noise.

By 22 September my best greenfield model was nowhere near the public notebooks: a public notebook whose recipe I could reuse scored **0.936** on the leaderboard, and my models were too weak to be worth a submission. I changed course.

---

## Phase 2: public slice layout, public labels, my own training (23 to 28 September)

- **Labels:** two public tables of LLM-read report labels (CC0 licence) replaced my keyword labels. Against the experts they scored **0.870** macro AUC, where my keyword labels scored **0.63 to 0.65**. This was the largest single gain of my campaign, and it came from a better teacher, not a better model.
- **Input:** my own cache of 80 slices per study ("dense80"), built with the public notebooks' test-time slice picker, so training and test used the same slices.
- **Training:** a CoAtNet at 384 px on RunPod GPUs (about $0.34 to $0.74 an hour).
- **Search:** an automated loop in which a DeepSeek LLM proposed one change at a time to a fixed training recipe and launched the pods (Post 06).

First submission with my own weights: fold-0 proxy **0.9366**, public **0.920**. The local proxy was optimistic by 0.017. The loop mostly varied learning rate, weight decay and epochs, and those changes stayed within ±0.003. I later blocked that axis in code, and on 2 October paused the loop's "strategist" role after 80 turns ($6.80) that had produced nothing new.

---

## Phase 3: my models inside the public stack (29 September to 8 October)

The strongest public stack at the time scored **0.943**. I added my CoAtNet models to it, either by putting one in place of a public CoAtNet inside the stack or by rank-blending them with the stack's final output.

| Submission | Public |
|---|---:|
| Public stack, one of its CoAtNets replaced by mine | 0.943 |
| + my best-label models, averaged over four seeds | 0.944 |
| + extra weight (+0.15) on the CoAtNet branch | **0.945** |
| + per-finding blends, self-trained labels, a fine-tuned DINOv2, or 15 to 20 of my models at blend weights 0.25 to 0.60 | 0.939 to 0.944 |

What I measured:

- **Self-training improved the labels but not the models.** Labels fused from the reports and from my models' image predictions agreed with the experts better (0.946 to 0.949, against 0.883 for the report labels), but models trained on them were flat (0.9315 to 0.9330 on gold-58).
- **Signal added inside a big stack is diluted.** My models carried about 0.25 of the final weight. A +0.011 gain on the experts showed as +0.001 on the leaderboard, and smaller gains did not show at all.
- **My models alone scored 0.928 to 0.939.** A model lifts a blend only if it is strong on its own and makes different mistakes from the rest. Mine were neither.
- **I found a leak in my own baseline.** A public checkpoint I had warm-started from had been trained on every training study, so my out-of-fold scores were inflated by about 0.03 to 0.04. Three of my model families looked like failures until I compared them with a clean baseline trained from general ImageNet weights.

---

## The pilot I parked (9 October)

On 9 October I tested an **LLM image reader**: Claude Opus with a slice viewer read two training studies end to end (69 to 81 views and about 200,000 tokens each) and marked each finding present or absent. It agreed with the experts on 17 of 24 answers. It handled ACL, effusion, Baker's cyst, obvious arthritis and MCL well, and struggled with the menisci, synovitis, fine cartilage loss, and telling a contusion from a fracture.

A test on 18 studies would have cost about $60. I parked it to save the money. **In hindsight this was my biggest mistake.** An LLM reading the images to build training labels is the step every top team took (Post 05).

---

## Phase 4: forking the new public notebooks (9 to 17 October)

From 9 October new public notebooks reached 0.950, then 0.954, 0.956 and 0.958. Hundreds of teams forked them, so a forked score did not change anyone's rank. I forked each new best:

| Date | Fork | Public |
|---|---|---:|
| 9 Oct | four public notebooks, unchanged | 0.950 |
| 14 Oct | a public blend of an expert-trained CoAtNet and a compact ConvNeXt | 0.954 |
| 17 Oct | an older version of a public blend | 0.956 |
| 17 Oct | the 0.958 versions of two public blends | **0.958** |

To see how the public steps were made, I read the notebooks. Each step from 0.950 came from **one new, independent model** rank-blended in at a weight of 0.2 to 0.5: one model with zoomed views of each side of the knee, or one trained on crops of the knee's compartments. A third general-purpose model at 0.25 added nothing.

My own experiments in this phase:

- **Fused sequences:** a fluid-sensitive slice, a matching non-fluid slice and their difference, stacked as the three colour channels of one image. It scored 0.930 alone, against 0.929 for its otherwise identical twin. Closed.
- **Training on a better model's ordering:** I trained on the order in which the public expert-trained model ranked the training studies, instead of on report labels. It scored **0.939** alone, against 0.929 for an identical control, a gain of +0.010. This was my best own-model result, and it was another label effect.

---

## Phase 5: specialists for the weak findings (12 to 22 October)

The 0.950 to 0.958 notebooks were weakest on Lateral OA, Synovitis, PF OA and the menisci. I trained specialists on crops of the relevant knee regions on RunPod, and read each finding's AUC on the leaderboard with **column probes**.

**Column probe:** submit real predictions in one column and 0.5 everywhere else. The other 11 columns each score 0.5, so the finding's AUC is 12 × score − 5.5, to within about ±0.006.

| Finding | Public notebook | My specialist alone |
|---|---:|---:|
| Lateral OA | 0.896 (0.950 notebook), 0.908 (0.958 notebook) | 0.908 |
| Medial meniscus | 0.980 | 0.980 |
| Lateral meniscus | 0.950 | 0.944 |
| PF OA | 0.926 | 0.920 |

The specialists caught up with the public notebook on two findings and beat it on none. Blended in at a weight of 0.4 to 0.5, every candidate still scored 0.957 or 0.958.

A related tool, the **reversal probe**, flips one column (1 − p) and reads how much the score drops. It told me which findings had room to improve before I spent GPU time on them.

---

## Finals and the private leaderboard

Kaggle orders identical scores by submission time, so a plain copy of a public notebook ranks behind every earlier copy. My two final submissions were:

1. The 0.958 public blend with my compartment specialist at 0.4 on Lateral OA and Medial meniscus (public 0.958 → private **0.941**).
2. A plain copy of the other 0.958 public blend (public 0.958 → private **0.942**).

The best private score among all 96 of my submissions was 0.942, so no choice of finals would have won a medal. All the public 0.958 notebooks finished at 0.941 to 0.942 private. They lost 0.016 between the two leaderboards, while the winners lost 0.009 to 0.013 (Post 05).

Of the 96 scored submissions, 55 came on or after 9 October, and 26 of those were probes. In total 43 of the 96 were probes of one kind or another.

---

## Where the time and money went

Across the campaign I launched **262 rented GPU pods that trained 359 models**, made **96 leaderboard submissions** and spent **about $300** on GPUs and LLM calls. The automated loop (Post 06) launched 133 of the pods; the rest came from my own scripts and by hand.

![Where the rented GPUs went](/images/rsna-knee/charts/search_loop_all_runs.svg)

*Pod launches by group, 24 September to 16 October, from the loop's activity log. One pod can train several models, such as the five folds of one recipe or two seeds. Pods that failed at start-up and were relaunched are counted each time.*

The loop's 83 fold-0 launches belong to only 32 distinct experiments. The rest were relaunches after pods vanished for lack of GPU capacity, downloads hung, or the loop ran stale code.

### What each group of runs found

| Group | Pods | What I tried | What I found |
|---|---:|---|---|
| Early label comparisons and two model families | 24 | The two public label tables against a blend of them; a region-based model ("Family A"); an encoder pretrained on fastMRI, a public knee MRI dataset ("Family B") | The two label tables were interchangeable. Family A failed on both rulers. Family B gave no gain on report labels (+0.03 on 29 experts, within noise) |
| Loop: fold-0 experiments | 83 | The search in Post 06 | Fold-0 0.9215 → 0.9366, public 0.920 |
| Loop: full-data models | 50 | Two seeds at a time of the best label sets, trained on every study from the public checkpoint | Used in blends. The warm start had seen every study, so they were judged on the experts and the leaderboard instead |
| Label rounds 0 to 8 | 68 | Round 0: teacher models. Round 1: five-fold students trained on teacher labels, at 224 and 384 px, with ResNet-50 and CoAtNet. Later rounds: graded labels, labels thresholded to match the experts, fastMRI pseudo-labels | Round 1 students gained +0.003 over their teachers. Round 2 labels were worse. Graded labels gained +0.003 on report labels and nothing on the experts |
| Region specialists | 37 | Full-resolution models for the knee regions behind the weak findings: the joint between thigh and shin, the kneecap joint, the fluid recess, bone marrow | Level with the public notebook on the findings they targeted, and below it on PF OA. Expert-matched thresholds lifted Lateral OA and Medial meniscus by one step |

### The architecture and recipe sweep (4 and 5 October)

An audit on the night of 4 October found that of 117 finished runs, only one had used image augmentation, none had trained beyond 20 epochs, and none had used a plain loss. I filled those gaps with a sweep on RunPod:

| Try | Result |
|---|---|
| CoAtNet at 224 px, five folds | Plateaued at 0.929 to 0.933 on the leaderboard |
| 288 px, 32 windows per study, backbone learning rate 1e-4 | 288 px would not run (the model's position encoding is fixed to one size); the others were closed or scored below their base |
| 30 and 40 epochs, a plain loss | Stopped on 4 October when I ended the own-model track; the plain-loss and 40-epoch runs were relaunched that night |
| Affine augmentation and drop-path | No gain at 20 epochs; +0.003 at 40 epochs |
| Heavy augmentation, 40 epochs | +0.0044 on report labels, the first recipe to pass my gate |
| EfficientNetV2-S, Swin-T, DINOv2-S, ConvNeXt-T / B / V2 | ConvNeXt-S was the best single model; the other ConvNeXt variants added nothing in a blend |
| Students trained on fastMRI pseudo-labels (four pods) | No gain, slightly worse |
| Mirrored and repeated test-time passes | No gain |

The gaps were real, and filling them changed little.

### What the submissions said

| System | Public leaderboard |
|---|---:|
| My best single model family (five folds, 224 px) | 0.933 |
| 15 or 20 of my models blended, no public models | 0.935 to 0.936 |
| The public stack alone | 0.943 |
| The stack plus 15 or 20 of my models, at weights 0.25 to 0.60 | 0.944 |
| Label variants on the leaderboard (round 1, round 4, graded labels) | 0.937, 0.934, 0.935 |
| Region specialists blended into the 0.958 public notebook | 0.957 to 0.958 |

By 6 October eight blends of my models with the stack had scored between 0.941 and 0.944, within 0.002 of the stack's 0.943. My own system had caught up with the stack and added nothing to it.

### The bill

| Item | Amount |
|---|---|
| RunPod GPU time | About $250 across 262 pods. About $172 by 5 October; the later queue pod, label round 8 ($9.63), nine specialists (about $20 on 13 October) and two specialist rounds on 16 October (about $35) took it to roughly this figure |
| DeepSeek, the automated loop | About $31 (relabels $21.98, strategist $6.80, planner $2.55) |
| DeepSeek, graded labels for all 4,407 reports | About $20 |
| Kaggle GPU | Free weekly quota, used for forks, probes and some training |
| Total | About $300, the cap I set on 23 September |

These are the repository's running tallies, not an invoice; RunPod's bill is the authority on the GPU figure. The money was not lost to a bug or a runaway pod. It went on one real problem that search could not solve: my labels were built from reports, and the winners' were built from images.

---

## Operational lessons

These cost me days, not points:

- **Stop a line of work after two null results.** I ran at least eight blends of my models against the same public stack and got the same answer each time. The first two told me enough.
- **Never loop on a refused submission.** A background job that retried a refused submission got my whole Kaggle account locked for about 40 hours, website included. A submit script should make one call and stop on any error other than the daily cap.
- **A forked notebook picks up the latest version of each dataset it uses.** Twice a fork scored 0.001 to 0.002 below its source, and once it failed three times, because a dataset had changed underneath it. Check the model files a notebook expects against each dataset's current contents before submitting.
- **Hidden-test run time varies.** The same code took 6 to 8.5 hours of the 9-hour limit. Every optional stage needs a time guard that falls back to the base output.
- **Kaggle's GPU quota (30 hours a week) runs out mid-week.** Use it only to save submission notebooks, and train elsewhere.
- **Unattended scripts on a laptop die** with sleep and reboots. Keep the machine awake (on macOS, `caffeinate`), run long jobs under the system's service manager (`launchd`) so they restart, and check the processes at the start of every session.

---

## What the campaign proved

1. **Labels were the ceiling, and I saw it twice without acting on it.** Public LLM labels instead of keywords gave my biggest gain. Training on a better model's ordering gave +0.010. A pilot for building labels from the images looked promising, and I parked it.
2. **Improving a shared public stack by 0.001 at a time does not win medals.** The public stack ended in a 1,322-team tie on both leaderboards. A medal needed a model that beat the stack on its own.
3. **Leaderboard probes were my most reliable ruler.** Column and reversal probes gave per-finding AUC on the real test exams. Gold-58 put models in the wrong order three times.
4. **Automation needs a goal it can reach.** The automated loop ran pods for weeks, but only over the parts of the recipe that did not matter (Post 06).

---

## Attribution

Series: [Post 01](/blog/rsna-knee/01-imaging-playbook/) · [Post 02](/blog/rsna-knee/02-eda-problem-shape/) · [Post 03](/blog/rsna-knee/03-first-simple-models/) · next: [Post 05](/blog/rsna-knee/05-winning-solutions/) · [Post 06](/blog/rsna-knee/06-agent-search-loop/).

Public notebooks I forked or built on (Apache 2.0): heliosli, goodpjw2008, evgendvorkin, jiweiliu, pjmathematician. Public report-label tables (CC0): pilkwang, dreaddevelopment.

The code, probes and full experiment log (`docs/STATUS.md`, `docs/experiments.md`, `docs/DECISIONS.md`) are in the public repository: [RSNA_Knee_Abnormality_Detection_Model](https://github.com/Girish011/RSNA_Knee_Abnormality_Detection_Model).
