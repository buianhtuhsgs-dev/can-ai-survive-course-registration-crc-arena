# RC3 extension checks

The 380 legs below use scripted players with one run in each seat and a fixed cost of 300 ms per decision. They are separate from the historical RC2 results. Each group within a task shares the same draw index. A single independent draw contains every condition and mirror. Intervals retain that pairing.

## Registration with a planned outage

[Raw results](../examples/tasks/blackout) · 30 underlying rush boards · 180 legs · public seed 801

Only scheduled blackout timing varies. Random failures and response loss are disabled. Each window is 1,500 ms long.

| Condition | Anchor completed | Planner completed | Change vs control for Anchor in pp [95% interval] |
|---|---:|---:|---:|
| No outage | 34/60 | 56/60 | Reference |
| 500–2,000 ms | 29/60 | 55/60 | −8.33 [−21.67, +5.00] |
| 3,500–5,000 ms | 32/60 | 57/60 | −3.33 [−10.00, 0.00] |

The early condition had the fewest Anchor completions in this sample. The uncertainty is large enough that the direction of the early effect is unresolved. The intervention can also slow rivals. Do not interpret this as a campus outage forecast. See [paired changes](../examples/tasks/blackout/contrasts.json) for both entrants.

### Trace cost

For these same 180 legs the full RC2 server trace serialization totaled 28,564,089 bytes. The compact RC3 leg file totaled 856,524 bytes, a 97.0% reduction in uncompressed log bytes. This comparison excludes metadata and uses the same policies, seeds, interventions and scores. The new format carries actions and observation digests. Reading the original full state requires regenerating it with the matching judge. These numbers measure log size under this workload. They do not measure speed or memory, nor imply the same saving for every task.

## Parcel Dispatch

[Raw results](../examples/tasks/dispatch) · 30 paired seed blocks · 180 legs · public seed 12012027

| Group | Greedy wins | Nearest wins | Greedy meets target | Nearest meets target |
|---|---:|---:|---:|---:|
| Bursts | 43 | 17 | 47/60 | 60/60 |
| Express | 25 | 35 | 30/60 | 43/60 |
| Steady | 34 | 26 | 45/60 | 60/60 |
| All | 102 | 78 | 122/180 | 163/180 |

Taking the highest-value feasible parcel earned 56.67% of the available points [46.11%, 66.67%]. Taking the shortest trip reached the delivery target more often. Greedy's completion difference was −22.78 percentage points [−33.89, −12.22]. The point interval includes 50%. Different groups favor different policies and the settings vary in several ways.

## External engine control

[Permits](../community/permits) is a known-answer test. With ten tokens and five auctions, the first policy bids one each time, while spend bids two. The latter should win every auction. It won [all 20 mirrored legs](../examples/tasks/permits) on ten blocks. This saturated example tests engine loading and score orientation. It should not rank agents.

## Verify all three

From this source checkout run the following. Read the community engine before authorizing its execution.

```bash
python3 -m crc_arena.tasks verify examples/tasks/blackout
python3 -m crc_arena.tasks verify examples/tasks/dispatch
python3 -m crc_arena.tasks verify examples/tasks/permits --trust-engine community/permits/engine.py
python3 -m tools.task_study
```

The last command also regenerates detailed traces for the size comparison and recomputes both within-board contrasts using 4,000 resamples of 30 paired blocks. To generate new copies of the public examples use fresh output folders.

```bash
python3 -m crc_arena.tasks run blackout-lab anchor planner --cases 30 --public-seed 801 --out runs/blackout
python3 -m crc_arena.tasks run dispatch greedy nearest --cases 30 --public-seed 12012027 --out runs/dispatch
python3 -m crc_arena.tasks run community/permits/task.json first spend --trust-engine community/permits/engine.py --cases 10 --public-seed 314 --out runs/permits
```
