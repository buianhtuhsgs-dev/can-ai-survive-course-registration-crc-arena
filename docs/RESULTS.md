# Development study and failure analysis

This study and the [separate baseline panel](BASELINES.md) use disjoint public worlds. The [study folder](../examples/study) contains row-level results, revealed worlds, local commitments and machine-readable reports. The source of the draw is [tools/study.py](../tools/study.py). Python 3.12.16, seed 20270101, 25 worlds per group, one mirrored pair per world. The same 225 synthetic worlds appear in each of five configurations. There are **2,250 legs and 225 distinct worlds**. These are algorithm runs, not 2,250 model calls or 2,250 independent test cases.

## The winner and the more reliable registrar can differ

Each Core comparison has 150 worlds and 300 legs. Higher points favor A. Completion differences are percentage points, A minus B. Brackets give 95% paired percentile bootstrap intervals from 4,000 draws stratified by regime. W/D/L refers to A.

| A vs B · cost per decision | A W/D/L | A points % [interval] | Complete A / B, of 300 | Difference in pp [interval] |
|---|---:|---:|---:|---:|
| Hybrid vs Repair · 100 ms | 253/25/22 | 88.5 [85.2, 91.7] | 294 / 297 | −1.0 [−3.0, 1.0] |
| **Hybrid vs Repair · 300 ms** | **225/18/57** | **78.0 [73.7, 82.2]** | **263 / 277** | **−4.7 [−8.0, −1.3]** |
| Hybrid vs Repair · 900 ms | 170/22/108 | 60.3 [55.0, 65.7] | 166 / 194 | −9.3 [−14.0, −5.0] |
| Repair vs Planner · 300 ms | 75/20/205 | 28.3 [23.7, 32.8] | 277 / 260 | +5.7 [2.3, 9.3] |
| Anchor vs Hybrid · 300 ms | 55/21/224 | 21.8 [17.5, 26.2] | 190 / 268 | −26.0 [−32.3, −20.0] |

At 300 ms, Hybrid and Repair both completed 243 legs. Quality favored Hybrid in 205 of these, Repair in 22 and neither in 16. Only Hybrid completed in 20 legs and only Repair in 34. Neither completed in three. Thus Hybrid won most duels while Repair delivered 14 more complete timetables. Repair also completed both seats on 86% of worlds versus Hybrid's 78%. Someone choosing a registrar to avoid missing a required course has reason to prefer Repair in this comparison.

The three-clock exercise changes the cost for **both** evaluated seats while leaving the background timing distribution unchanged. It estimates sensitivity to a timing rule. It does not show that extra deliberation improves reasoning or measure any provider's serving speed.

![Scores and completion at three fixed costs](core.svg)

## Transfer and diagnostic controls

| Pair, 300 ms | Transfer, A points | Transfer completion A / B | Threshold, canceled enrollments A / B |
|---|---:|---:|---:|
| Hybrid vs Repair | 71.5% | 82 / 89 of 100 | 0 / 0 of 50 |
| Repair vs Planner | 39.5% | 91 / 71 of 100 | 0 / 5 of 50 |
| Anchor vs Hybrid | 18.0% | 35 / 87 of 100 | 23 / 0 of 50 |

The cancellation diagnostic exposes the anchor rule's indifference to minima. It barely separates Hybrid from Repair at the standard clock. Both can often identify the single unrestricted alternative. A high score here is weak evidence of forecasting skill. The 25 worlds in this group are too few to characterize rare failures. The public algorithms do not model peer collusion.

### Does the second entrant matter?

In the [opponent ablation](../examples/study/ablation.json), keep Hybrid in its assigned seat on each of the 450 legs at 300 ms, combining all three tracks **only for this mechanism check**. Replace Repair with an immediate finish and replay the same world. Hybrid's terminal section set changed in 102 legs. Coverage or earned Q changed in 78. Completion changed in 26, with 21 gains and 5 losses when Repair left. Even a withdrawal can hurt because other students and queue timing change. The experiment isolates total participation within this simulator, without identifying a particular seat theft.

### When opportunities disappear

[Full diagnostic CSV](../examples/study/repair-planner-300/diagnostics.csv) · In 300 Core legs, Repair first lost all structural completions before close 24 times. The triggering event came from the background in 23 cases and the rival in one. Planner reached zero 39 times, including two after its own action. In 13 Repair legs and 22 Planner legs at least one route later reopened. A positive option count can still end in failure. The diagnostic conditions on keeping all held classes, so a drop can create a new route.

The offline viewer deliberately selects board 0, seat 0 from a **different public demo**, seed 20 over churn, outage and shift. This case starts with 2,780 options. Hybrid's first zero occurs at 9,856 ms. Three closures and two recoveries leave it short of all nine. Two successful writes lost their acknowledgements. The opposite seat wins on the mirrored leg. This case was selected for teaching after inspection. It has no evidential weight in the table.

## One live text-agent exercise

[Rond versus Planner](../examples/relay) used one fresh random Core world and two new assistant sessions with no conversation history. Each session received the public rules and one seat's observations through a supervised text relay. The second session started after the first ended. Each was instructed to play to win and use only its own view. The relay restricted the message contents. The sessions shared an underlying workspace with the host and followed an instruction to use only their own relay command. This was procedural blinding, without a file-level isolation guarantee or independent timestamp.

Both legs drew. Both entrants kept nine courses and scored Q = 0.6725 in each leg. The assistant experienced one timeout on each seat and logged in again. There were 24 assistant decisions across the pair, unmetered. No named model version or cross-provider result is inferred from this sample. It is an integration example only. The separate API connector was exercised with local mock servers.

### Recheck

Run `python3 -m tools.check_release --jobs 4` from the repository root. It regenerates the scripted results, counterfactual control, plotted SVG, opportunity exports and both HTML examples. It checks the relay code digest and replays the two recorded trajectories offline. It cannot authenticate who generated the recorded actions. The historical RC1 material in [archive/rc1](../archive/rc1) is separate from every result above.
