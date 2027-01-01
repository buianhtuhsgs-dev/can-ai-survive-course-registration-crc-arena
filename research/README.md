# Which seat should you try to get first?

**The Timetable Is Optimal. Now Try to Get It. — CRC Arena for Multi-Agent Course Registration**

The question is whether two ways to acquire the same optimal schedule can switch rank when surrounding agents change their priorities. The principal endpoint is possession of all nine courses at settlement. The original arena's duel score is a separate endpoint. All worlds are synthetic. All included policies run locally. No model credentials or university access are needed.

## The missing variable is who else is in the queue

In the first matched experiment, Early and Late held all nine courses 188 and 187 times out of 384, respectively. Change the priorities of 17 other students and the more successful order flips. The gap is +23.96 percentage points in one crowd and −23.44 in the other. That gives a difference of 47.40 points. Only 19 of the 192 world–position pairs had a strict winner that actually changed sides.

**Does the result depend on giving the crowd a shared priority?** We ran a new experiment on 192 fresh worlds. Every row below uses those same worlds and two positions. A gap is the difference between Early and Late completion percentages. An interaction subtracts the second gap from the first.

| Paired crowd rules | First gap | Second gap | Interaction in points [95% interval] | Pairs with opposite winners |
| --- | ---: | ---: | ---: | ---: |
| Scripted priorities, C vs D | +19.27 | −25.00 | 44.27 [37.76, 51.04] | 38/384 |
| Individual preferences vs personal planning, A vs B | −4.69 | −5.73 | 1.04 [−3.13, 5.21] | 1/384 |
| Shared priorities on individual lists, P vs Q | +7.81 | −9.90 | 17.71 [10.42, 25.00] | 9/384 |

The two individual planning rules often agree on which course to try first. In the last row, each background student keeps their individual course requirements and time preferences. We change how 17 students prioritize two blocks of courses. That final control was designed after observing the individual results. Read the [design, interpretation and caveats](crc-personal/README.md). These estimates concern scripted environments. They do not measure how often students at any university share priorities.

### What changed in this research release

The original engine and its duel results remain frozen. This directory adds a [separate assistance task](crc-pilot/TASK.md), a released five-policy trial, and follow-up experiments. In response to an internal methodological review we added three fresh replicates across 56 priority blocks, a population generated without the focal order, an exploratory alignment control and a second implementation checking matched choices. Full scripts, leg data and [checksums](SHA256SUMS) are included. This is development evidence, with no externally hosted contest or peer-review claim. The AI-generated Guest policy runs as a fixed Python program.

## First look, without a simulator

From the repository root run `python3 research/check_results.py`. From inside this directory run `python3 check_results.py`. This standard-library check verifies the enclosed file fingerprints and reconstructs both crowd contrasts, strict reversals and the transfer result from individual outcomes. Expected output includes these lines.

```text
Planner | E 111 vs 65 | L 77 vs 122 | interaction 47.40 pp | strict 19/192
Support | E 111 vs 69 | L 79 vs 125 | interaction 45.83 pp | strict 16/192
Partitions | interaction 37.50 pp | strict 35/56
```

Each comparison lists Early first. The first two strict counts apply to individual world–position pairs. The third applies to means over six worlds and two positions per priority block. The two units must be kept distinct.

## Reproduce from the engine

This supplement accompanies the public [CRC Arena source](https://github.com/buianhtuhsgs-dev/can-ai-survive-course-registration-crc-arena/tree/7d2085f038ea2cf717f0a03fae4dd302be0acd4d). Use Git and CPython 3.12.16 with assertions enabled. The version is part of the local manifest. Use LF endings and a clean checkout on Linux. Numerical scripts use the standard library. The repository supplies the engine and the original experimental records. Once the checkout is available the simulations run offline.

Run these commands in a POSIX shell, starting in this directory (`cd research` if starting from the repository root). The instructions create a separate clean engine checkout in the working folder. Alternatively, use `git worktree add --detach crc-arena 7d2085f038ea2cf717f0a03fae4dd302be0acd4d` here from a full Git checkout and skip the clone step. The original engine checkout and the analysis directories will be siblings. A clean local checkout at the expected tree can be used directly.

```sh
git clone https://github.com/buianhtuhsgs-dev/can-ai-survive-course-registration-crc-arena.git crc-arena
cd crc-arena
git checkout --detach 7d2085f038ea2cf717f0a03fae4dd302be0acd4d
git rev-parse 'HEAD^{tree}'
# Expected tree 693f0aae5aadd436132c8dec42a49de3d9083ad1
export PYTHONPATH="$PWD"
export PYTHONDONTWRITEBYTECODE=1
P=../crc-pilot
R=../crc-review-extra
T=../crc-transfer
V=../crc-event-check
python3 -m unittest discover
python3 "$P/exam.py" verify "$P/trial" --jobs 4 --expect 7baf9ade79118dae183e21f834a0dddc0236cc4b52ac95a57b7b87bd34ecc092
python3 "$R/alternate.py" verify --jobs 4
python3 "$R/profiles.py" verify
python3 "$T/partitions.py" --verify --jobs 4
python3 ../crc-repeats/replicate.py --verify --jobs 4
python3 ../crc-personal/personal.py --verify --jobs 4
python3 ../crc-personal/alignment.py --verify --jobs 4
python3 ../crc-choice/choice_check.py --negative-controls
python3 "$P/reproduce.py" . --jobs 4
```

The first simulation check replays 1,920 legs with Planner. The next two verify the corresponding substitute-rival panel and the profile summary. The partition check compares 2,688 fresh-world legs with the supplied CSV and JSON. The three replicates add 8,064 legs. The personal and alignment checks share 192 worlds, adding 3,072 and 1,536 legs respectively. The final command reproduces the supporting supply, population and inventory studies in a temporary directory. Lower the worker count on small systems. No timing results depend on wall-clock speed.

The following scripts print JSON. Compare parsed JSON values with the named files. Continue in the checkout and keep the shell variables above.

```sh
python3 "$P/scorecheck.py"               # crc-pilot/scorecheck.json
python3 "$P/witness.py"                  # crc-pilot/witness.json
python3 "$P/probe.py"                    # crc-pilot/probe.json
python3 "$P/ablation.py"                 # crc-pilot/ablation.json
python3 "$R/pooled.py"                   # crc-review-extra/pooled.json
python3 "$T/bounds.py"                   # crc-transfer/bounds.json
python3 "$V/event_check.py" --jobs 4     # crc-event-check/event_summary.json
python3 "$V/mutation_check.py"           # crc-event-check/mutation_summary.json
python3 ../crc-choice/choice_check.py --jobs 4  # crc-choice/choice_summary.json
python3 ../crc-personal/first_choice.py         # crc-personal/first_choice.json
```

## Where the evidence lives

| Paper | Data and interpretation |
| --- | --- |
| Sections 3–6 | `crc-pilot/TASK.md`, `opening.json`, `blind.py`, `exam.py` and the pinned upstream source specify the setting and controls. |
| Tables 5–6, Fig. 1 | `crc-pilot/followup.csv`, `analysis.json`, `mixtures.csv`, `mixtures.json` and `witness.json`. These are exploratory and distinct from the five-policy matched draw. |
| Table 7, Fig. 2 | `crc-pilot/trial/legs.json`, `scores.json`, `crc-review-extra/support_legs.json`, `support_summary.json` and `pooled.json`. The same 96 worlds appear under both rivals. |
| Table 8 | `crc-transfer/bounds.py` groups the four binary potential outcomes within a world and position. `bounds.json` retains all observed matrix patterns. |
| Fig. 3 | `crc-review-extra/profiles.csv` and `crc-transfer/partitions.csv`. Every three-course block among eight courses occurs once per profile. The split is common, the 17 actors' internal orders vary. The focal policy retains canonical order in each block. |
| Section 7.7 | `crc-pilot/probe.json` and `ablation.json`. The passive probe does not enroll. The component test removes two demand terms together. |
| Section 7.6 | [Partition replication](crc-repeats/README.md) across 1,008 new worlds and 336 fixed strata. The first transfer panel is deliberately kept separate. |
| Table 9 | [Personal priorities](crc-personal/README.md) and the exploratory alignment check on the same 192 worlds. |
| Table 10 | [Choice audit](crc-choice/README.md) independently derives the focal requests and checks the priority intervention on 768 original matched legs. `crc-event-check` reconstructs the original server with a second method. `crc-pilot/scorecheck.json` concerns final scores. History digests and outcomes in `crc-pilot/trial` concern the separate matched experiment. |

The delivered figures are vector PDFs. From this directory use `python3 paper/figures.py` to regenerate them in place with Matplotlib 3.10.8. Input records are included in this directory. A rebuild can change binary PDF metadata or formatting. Check the archive fingerprints before rebuilding.

## Interpretation and reuse

The upper envelopes refer only to the two prespecified order policies. The 47.40-point interaction is a difference of two gaps. It is neither the proportion of individual reversals nor the advantage of a deployable selector. The bootstrap resamples base worlds within each profile. Rival substitution does not add independent worlds. The first transfer study has one draw per block–profile cell. Three additional draws per cell are analyzed separately in the replication study.

The included trial has been revealed. Treat it as development data. The initial local commitment has no independent timestamp. For new evaluations consult `crc-pilot/BLIND.md` and the instructions for fresh draws in `crc-pilot/README.md`. Use only reviewed code in this in-process runner. A public contest needs an isolated judge and fresh private cases. No language model made live registration choices. AI tools assisted with implementation, experiments, analysis and writing as disclosed in the paper.

Code is released under the enclosed MIT license. The upstream simulator retains its original MIT notice. The root SHA256SUMS covers the original contents of this supplement apart from the checksum file itself.
