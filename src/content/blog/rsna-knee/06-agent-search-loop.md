---
title: "Letting an Agent Run the Search: What MLEvolve-Style Search Did for Me"
description: "31 experiments and 38 free blends: a good harness around the wrong search space"
project: rsna-knee
order: 6
---

This is Post 06 of the [RSNA Knee Imaging Playbook](/projects/rsna-knee/). [Post 04](/blog/rsna-knee/04-full-campaign/) mentioned an automated search loop in one paragraph. This post covers it in full. I adapted the ideas of **MLEvolve**, an agent that searches over machine-learning experiments, to this competition, and let it plan, launch and score training runs on rented GPUs from 24 September to 2 October 2026. Below is how I built it, what it found, and where it failed. The cost of the whole campaign, including the many runs outside the loop, is in Post 04.

**Short answer:** the harness was useful, and the search inside it was not. The loop ran 31 training experiments and 38 free "dream" blends unattended, plus 50 jobs that trained full-data models for blending. It made every result comparable, and its best run later became my clean reference model. But it searched the wrong levers. Its best model scored **0.920** on the public leaderboard, below the public notebook it started from (0.936).

---

## Words used in this post

| Term | Meaning |
|---|---|
| Agent | A program in which an LLM decides the next action and calls tools to carry it out |
| Controller | My own Python code that ran the loop: it checked every proposal, launched pods and recorded results |
| Planner | The LLM role (DeepSeek) that proposed the next experiment |
| Pod | A rented GPU machine on RunPod |
| Fold-0 score | Macro AUC on one fixed fifth of the training studies, against report-derived labels; the loop's local "proxy" score |
| Relabel | An LLM job that re-reads the reports and rewrites the labels for chosen findings |
| Dream | A blend of saved predictions from finished runs, scored without any new training |
| Training window | Three neighbouring MRI slices fed to the model as one image |

---

## The short version

| Question | Answer |
|---|---|
| What did I build? | An MLEvolve-style search loop: an experiment graph, a memory with a ban list, a fixed recipe the LLM could edit, free "dream" blends, and DeepSeek as planner |
| How long did it run? | The fold-0 search from 24 to 29 September; a DeepSeek "strategist" from 29 September to 2 October |
| How much did it run? | 31 fold-0 experiments (15 finished, 16 failed; 83 pod launches in all), 38 dreams, 50 full-data jobs (100 models), 150 planning steps, 80 strategist turns, 16 relabel jobs |
| What did it cost? | About $66 of GPU time up to 1 October and about $31 of LLM calls |
| Best result | Fold-0 score 0.9215 → 0.9366 (+0.015); public leaderboard 0.920 |
| What moved the score | Training labels and the number of training windows per study. Learning rate, weight decay and epoch changes moved it −0.014 to +0.002 |
| Best single finding | An LLM relabel of Synovitis: 0.80 → 0.87 on the experts, in 4 of 4 models |
| What I kept | The experiment graph, the fixed protocol, judging labels one finding at a time, and the submission gate |
| What I stopped | The fold-0 search on 29 September; the strategist on 2 October |

![The search loop's training runs and dreams](/images/rsna-knee/charts/search_loop_nodes.svg)

*Each dot is one finished fold-0 experiment, placed by launch time and coloured by what it changed. The dashed line is the best dream blend of finished runs. Crosses are runs that failed.*

---

## Why I tried it

On 23 September I was far behind. My greenfield models scored about 0.59 on the 58 expert-labelled studies, and a public notebook scored 0.936 on the leaderboard. I had four weeks, a $300 cap and one laptop. Driving every GPU job by hand meant idle GPUs between jobs and constant monitoring.

Two papers suggested a way to search cheaply:

- **[MLEvolve](https://arxiv.org/html/2606.06473v1)** ([code](https://github.com/InternScience/MLEvolve)) treats machine-learning engineering as a graph search. Each node is an experiment. A Monte Carlo graph search picks which node to extend next, a "retrospective memory" stores what worked and what failed, a planner model proposes changes, and a coder model writes them.
- **[Dream-RSI](https://arxiv.org/html/2609.14858v1)** ([code](https://github.com/zhengkid/Dream-RSI)) treats a finished experiment tree as a replay world: some new ideas can be scored from saved predictions, with no new training. I called these **dreams**.

My plan at the time said it plainly: these tools make search cheaper and stop repeats, but they do not create the extra accuracy I needed. That had to come from better labels or better input.

---

## How I adapted MLEvolve

Running MLEvolve as published on raw MRI would have spent my budget on install failures and on ideas I had already ruled out. I kept its mechanisms and changed the rest.

**1. A fixed recipe instead of free code.** The planner could not write training code. It could only change fields of a fixed recipe (`agent/genome.py`): the image cache, the label set, the number of training windows per study, epochs, learning rates and weight decay. Each value came from a short menu. A main step changed one field; branch steps could change two or three.

**2. Memory with a ban list.** The fixed half of the memory (`agent/memory/cold_start.md`) held every measured result from August and September, including a list of banned ideas: unfreezing the backbone on noisy labels, training longer after the expert score peaked, many-backbone ensembles, and judging small changes on the 58 experts. The ban list blocked the planner's very first proposal, to unfreeze the backbone, which had collapsed the expert score by 0.114 on 21 September.

**3. The experiment graph and search.** `agent/journal.py` stored every node with its parent, recipe, scores and cost. `agent/search.py` picked the next parent with a tree search (UCT, a rule that balances the best node so far against nodes tried less often) and chose an operation: extend the best node, branch from a sibling, cross two branches, or combine several. Reward followed the paper: −1 for a failed run, 1 for a valid run with no gain, 2 for a new best on its branch.

**4. A fixed, paired protocol.** Every run used seed 42 and the same five folds, and trained on folds 1 to 4. The **fold-0 score** was macro AUC on the 870 fold-0 studies where the two public LLM label tables agreed. The 58 expert studies were split into 29 for checking and 29 held out, and the planner never saw the held-out score. A child counted as a gain only if its seed, folds and image cache matched its parent's.

**5. Dreams first.** After each finished run, the loop rank-blended the saved fold-0 predictions of the best runs, in pairs and greedily per finding. Dreams cost nothing and took seconds.

**6. DeepSeek as planner, with tools.** DeepSeek (its Flash and V4 Pro models) planned through function calls: `launch_runpod_train`, `request_relabel`, `get_runpod_status` and `stop_search`. The controller checked every proposal before anything ran.

**7. Hard limits.** One pod at a time, a $300 cap covering GPU and LLM spend, my approval for any action over $10, and no leaderboard submissions by the agent. Creating a file named `STOP` halted the loop.

The loop ran under `launchd`, the macOS service manager, so it restarted after crashes and reboots.

---

## How it ran

| Date | What happened |
|---|---|
| 24 Sep | Loop live. Baseline run (public recipe, public labels): fold-0 **0.9215**. First relabel (Lateral meniscus, Fracture): **0.9259** |
| 25 Sep | An image-cache download hung for 3.7 GPU hours. My own 80-slice cache ("dense80") became the default |
| 26 Sep | The loop idled for about 7 hours: the search picked dream nodes as parents, which cannot be trained, and the relabel cap blocked every tick |
| 27 Sep | I decided DeepSeek should handle every idle tick and could edit an approved list of harness files. Many pods vanished because RunPod had no spare GPUs |
| 28 Sep | 12 and 16 training windows per study ran out of GPU memory and were banned in code. Best run **0.9366** (20 epochs). First leaderboard score for my own weights: **0.920** |
| 29 Sep | Fold-0 search retired. Submissions moved to the public stack plus my full-data models. The DeepSeek "strategist" started |
| 30 Sep | Self-training through the loop closed: fused labels gave no better models |
| 2 Oct | I paused the strategist |

---

## What the search found

The 15 finished runs, grouped by what they changed:

| Change | Runs | Fold-0 score | Effect |
|---|---:|---|---|
| Baseline (public recipe) | 1 | 0.9215 | reference |
| Label set, same input | 6 | 0.9233 to 0.9362 | up to 0.011 between label sets on the same cache |
| My 80-slice cache | 1 | 0.9205 | −0.005 against the same labels on the public cache, at first |
| 8 training windows per study instead of 12 | 1 | 0.9344 | **+0.014**, the largest single step |
| Learning rate, weight decay, epochs | 6 | 0.9200 to 0.9366 | −0.014 to +0.002 against the parent |

Three observations:

1. **The largest gain came from outside the planner.** The switch from 12 to 8 training windows was the controller's fallback: when DeepSeek stopped without a valid proposal, the controller trained the next untried value on the menu. It came right after a 16-window run had run out of GPU memory.
2. **Optimiser changes were noise or worse.** Six one-field changes to learning rates, weight decay and epochs landed between −0.014 and +0.002. On 29 September I closed this axis in code, so the planner could no longer propose it.
3. **Dreams beat every single run, and I never used them.** The best four-way dream blend scored **0.9407**, +0.004 over the best single run. By the time it existed I had moved submissions to the public stack, which had no slot for fold-0 models.

**The proxy was optimistic.** The best run scored 0.9366 on fold 0 and **0.920** on the public leaderboard, a gap of 0.017. The proxy measured agreement with report labels on studies where two LLM label tables agreed. Those are the easier studies, and the hidden test is graded from images.

---

## The strategist and the relabels

From 29 September a second DeepSeek role, the **strategist**, ran every 45 minutes while pods trained. It could analyse per-finding results, request relabels, queue full-data training jobs, and build (but not submit) blend notebooks.

The best result of the whole loop came from here. One relabel re-read every report for Synovitis, PF OA and Lateral OA. In four trained models it lifted **Synovitis from 0.80 to 0.87** on the experts. The same relabel **lowered PF OA from 0.86 to 0.80–0.84**, even though its label check said the PF OA labels had improved (0.888 → 0.922 on 29 experts).

That taught me a rule I kept: **judge a label change by models trained on it, one finding at a time**, not by how well the labels themselves agree with the experts. A combined label set (the earlier relabel, with Synovitis taken from the new one) gave both of its models 0.932 on the experts; every other label set gave 0.923 to 0.928.

The rest of the strategist's work was weaker:

- 44 of its 80 turns ended with no action, usually because every route was capped or closed.
- 62 of the 80 turns ended in free text instead of the required JSON.
- A bug in the seed cap let it train six seeds of one label set (about $3) before I fixed it.
- It kept proposing more seeds of models I already had.

I paused it on 2 October. My policy file records the reason: its turns had produced only seed proposals I had not approved and stops without valid JSON.

---

## Where the agent behaved badly

These are the failure patterns I saw, with counts from the activity log:

- **It repeated itself.** The planner proposed relabelling Fracture 25 times on 25 and 26 September, with small changes of wording. The memory stored results, but it did not stop near-duplicate ideas. The relabel cap rejected 21 proposals.
- **It stopped without acting.** 22 planner calls ended with no valid tool call. I made `stop_search` refusable and added a mandatory retry.
- **The search picked untrainable parents.** Dream nodes scored best, so the tree search selected them, but a blend has no recipe to train. The loop idled for about 7 hours until I made the controller map each dream to its best real parent.
- **A long-running process ran stale code.** Fixes reached the loop only after a restart. Once a stale import made every tick fail for about 2 hours; once a new setting was silently ignored.
- **Rented GPUs failed often.** Of the 16 failed runs, 8 found no GPU capacity, 5 finished without results, and the other 3 were a hung download, a clash between two pods, and a run stopped by the new memory ban. They cost 8.1 of 64.1 GPU hours. I added heartbeats, detection of pods that had silently died, and automatic relaunches.

---

## What the loop cost

| Item | Amount |
|---|---|
| Fold-0 training runs | 64.1 GPU hours on RTX 3090 and 4090 cards at $0.22 to $0.74 an hour (8.1 hours on failed runs) |
| DeepSeek relabel jobs | 16 jobs, $21.98 (2 changed nothing) |
| Strategist turns | 80 turns, $6.80 |
| Planner | 150 planning steps, $2.55 |

The loop's LLM side cost about $31. Planning itself was cheap; relabels were where the LLM money went. The loop's own ledger of pod costs reads about $66 up to 1 October, a small part of the campaign's roughly $300. Post 04 accounts for the rest: 262 pods in all, of which the loop launched 133.

---

## What helped

1. **One protocol for every run.** A fixed seed, folds and held-out experts made the 15 runs directly comparable. My best fold-0 run later became the clean reference for my own models, after I found that a public warm-start checkpoint had seen every training study (Post 04).
2. **The ban list.** It blocked the backbone-unfreeze idea on the first call and kept old dead ends closed.
3. **Dreams.** 38 blends at no GPU cost told me how much blending could add (+0.004) before I spent anything on it.
4. **Judging labels one finding at a time.** The Synovitis gain and the PF OA loss were only visible because the loop scored each finding separately.
5. **Hard limits.** No agent submissions, my approval above $10, one pod at a time. The agent never spent money I had not planned.

## What did not

1. **The search space was the ceiling.** The recipe the agent could edit held learning rates, epochs and label tables built from reports. The winners' gains came from labels read from the images and from finding the knee before classifying it (Post 05). No amount of search over my recipe could reach those.
2. **A proxy built from report labels.** It ranked runs reasonably but overstated the leaderboard by 0.017, and the agent optimised it.
3. **Planner quality.** A cheap model with tools proposed small, repeated, often invalid changes. Most real decisions (the 80-slice cache, 8 training windows, the move to the public stack, closing self-training) came from the controller's rules or from me.
4. **An agent cannot fix a strategy.** The loop made each step cheaper but kept me moving in small steps. By 29 September the right move was to change strategy, and that was my decision to make.

---

## Compared with the winners

The 1st-place team also used an AI agent for research, and says it drove most of their model gains (Post 05, section 8). The differences are instructive:

| | 1st place | Me |
|---|---|---|
| Agent's job | Propose and run experiments on how to use new annotations (region and lesion boxes) | Change fields of a fixed recipe |
| Search space | Open: new heads, pooling, crops | Closed: learning rates, epochs, label tables, training windows |
| Labels | Built first, by LLM agents reading the images | Report labels, relabelled from report text |
| Model and oversight | A frontier model (Claude Opus 5.5), with a person choosing directions | DeepSeek Flash and V4 Pro, mostly unattended |

An agent searches inside the space you give it. Theirs was given the right problem; mine was given a small, well-fenced one.

---

## Lessons

1. **Decide the levers before you automate the search.** Automating the wrong search space only finds the wrong answer faster.
2. **Keep the harness, even if the search fails.** The experiment graph, fixed protocol and limits were worth building on their own.
3. **Make the ruler match the test.** A proxy built on the training labels rewards fitting the training labels.
4. **Judge label changes by trained models, one finding at a time.**
5. **Block near-duplicates, not just exact duplicates.** A memory of results is not a memory of ideas.
6. **Run dreams even when you train.** They are free, and they tell you what blending is worth.
7. **A cheap planner is cheap for a reason.** Planning cost $2.55 and produced little; for the winners, one strong model with a person choosing directions did better.
8. **Restart long-running agents after every code change,** and log every tick, so failures are found in minutes, not hours.
9. **Count pods, not experiments, when you budget.** My 31-experiment loop needed 83 pod launches, and the campaign around it needed 262 (Post 04). A cap on experiments is not a cap on pods.

---

## Attribution

Series: [Post 01](/blog/rsna-knee/01-imaging-playbook/) · [Post 02](/blog/rsna-knee/02-eda-problem-shape/) · [Post 03](/blog/rsna-knee/03-first-simple-models/) · [Post 04](/blog/rsna-knee/04-full-campaign/) · [Post 05](/blog/rsna-knee/05-winning-solutions/).

Methods: [MLEvolve](https://arxiv.org/html/2606.06473v1) ([code](https://github.com/InternScience/MLEvolve)) and [Dream-RSI](https://arxiv.org/html/2609.14858v1) ([code](https://github.com/zhengkid/Dream-RSI)). I used their ideas in my own code, not their packages.

The loop's code is in `src/rsna_knee/agent/`, its experiment graph in `agent/runs/journal.json` and its tick-by-tick log in `agent/runs/activity.jsonl`. Decisions and results are in `docs/DECISIONS.md` and `docs/experiments.md`, in the public repository: [RSNA_Knee_Abnormality_Detection_Model](https://github.com/Girish011/RSNA_Knee_Abnormality_Detection_Model).
