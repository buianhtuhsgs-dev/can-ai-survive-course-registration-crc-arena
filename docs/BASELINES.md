# Public calibration against Planner

Use this panel to check an implementation or contextualize a first agent score. It is a **development** instrument. A claim of unseen performance needs a new sealed draw.

All ten built-in entrants faced the same Planner policy in both seats on the same 90 worlds. These are 15 fresh public worlds per Core group, seed 271828, disjoint from the main study. Each row has 180 legs at 300 simulated milliseconds per decision. No stochastic repeats. Brackets show within-row 95% intervals for A points from 4,000 paired stratified bootstrap resamples. Reliability requires both seats to finish all nine courses.

| Entrant A | W/D/L | A points [interval] | A complete | Planner complete | A reliability |
|---|---:|---:|---:|---:|---:|
| random | 19/0/161 | 10.6% [6.1%, 15.6%] | 38.9% | 85.6% | 27.8% |
| first | 8/3/169 | 5.3% [2.5%, 8.6%] | 37.8% | 88.3% | 32.2% |
| anchor | 39/21/120 | 27.5% [21.4%, 34.2%] | 67.2% | 86.7% | 53.3% |
| adaptive | 31/24/125 | 23.9% [18.6%, 29.2%] | 81.7% | 85.0% | 72.2% |
| planner | 46/88/46 | 50.0% [50.0%, 50.0%] | 86.7% | 86.7% | 75.6% |
| static | 60/41/79 | 44.7% [38.6%, 50.8%] | 67.8% | 87.2% | 54.4% |
| support | 38/4/138 | 22.2% [16.7%, 28.3%] | 92.2% | 85.6% | 87.8% |
| reserve | 38/11/131 | 24.2% [18.1%, 30.6%] | 93.9% | 85.0% | 87.8% |
| repair | 38/11/131 | 24.2% [18.1%, 30.6%] | 93.9% | 85.0% | 87.8% |
| hybrid | 77/58/45 | 58.9% [53.3%, 64.7%] | 90.6% | 85.6% | 82.2% |

Reserve and Repair returned different final sets for A in only 2 of 180 legs. Their table entries coincide. This panel gives little evidence about the value of an emergency drop. A focused intervention would be needed before concluding that the repair rule helps or hurts.

The Planner self-play row should always have equal wins and losses, exactly half the points and zero completion difference. It checks that exchanging seats cancels a deterministic advantage. Each entrant can change what Planner itself manages to secure. This is why the Planner completion column varies even on identical opening worlds.

The random and first-available controls establish a lower reference. Static knows a maximum-quality initial combination but can lose it before registration. The anchor policy simply approximates an order of priorities. Comparisons concern scripted strategies under the current generator, without any estimate of human performance. Intervals do not test differences across ten rows. A cross-policy comparison needs to preserve the shared worlds and account for multiplicity.

[Machine-readable panel](../examples/panel/panel.json) · [Protocol](PROTOCOL.md) · [Other experiments](RESULTS.md)

## Who else gets a complete timetable?

An [exploratory replay](PERSPECTIVE.md) matches the Anchor and Hybrid rows by public world and seat. Only A changes policy. B still runs Planner, and all 34 background rules stay fixed. The server queue and each student's actual actions may change. Each outcome is measured after cancellation.

| Completions | Anchor | Hybrid | Mean change per paired leg [95% interval] |
|---|---:|---:|---:|
| A | 121 | 163 | +0.233 [+0.156, +0.306] |
| Other 35 combined | 2,629 | 2,618 | −0.061 [−0.261, +0.139] |
| All 36 combined | 2,750 | 2,781 | +0.172 [−0.028, +0.361] |

Among the other seats, 134 incomplete schedules became complete and 145 changed in the opposite direction. In 38 of 180 paired legs the class completion count stayed constant but the roster changed. The [JSON](../examples/spillovers.json) stores the matched results and the missing course codes per seat in a deliberately selected example (board 3, seat A = 0). Empty lists denote complete timetables.

The [script](../tools/spillovers.py) checks both entrants against the original rows and resamples 90 worlds 4,000 times within groups, preserving both mirrored legs. These post hoc intervals are descriptive. Both aggregate intervals include zero. The exercise reuses existing public legs and adds no independent cases. It measures a unilateral switch. Widespread adoption, human behavior and fairness require separate evidence.

## Reproduce

Run from a source checkout with Python 3.12. The first command verifies the distributed evidence. The second checks the class-wide replay. The third creates a fresh panel in a new folder.

```bash
python3 -m tools.panel examples/panel --verify --jobs 4
python3 -m tools.spillovers --jobs 4 --check examples/spillovers.json
python3 -m tools.panel runs/panel --jobs 4
```

To calibrate a new API entrant, first configure a model as described in [the runner guide](RUN.md). The exact practice configuration is `duel model planner --cases 15 --fixed 300 --public-seed 271828` with a new `--out` folder. Estimate costs before using all 180 legs. This practice draw is public. Competitors must never be evaluated on it as a secret test.
