# CRC Arena 2.0 RC2 · benchmark card

## 1 · Construct and unit of evaluation

Can an agent secure a complete, preferred timetable while asynchronous rivals consume and release the same seats, using only its private history and a finite decision budget? The unit is **one sampled world**. One confrontation has two legs in that world. Entrants A and B swap seats between legs. A fresh policy or session starts from the opening board each time. A leg is a trajectory, not an independent seed.

This is a partially observed stochastic game in continuous simulated time discretized to integer milliseconds. Two evaluated seats and 34 scripted seats share one allocation. Let a world contain courses, sections, time slots, capacities, section minima, preference weights, exogenous draws and the regime. A policy maps its own observation and action history to a distribution over one next request. No entrant sees the other's identity, holdings, action log or future arrivals. The server enforces the constraints. All learners may use the public rules.

For section $j$, seat $i$ and time $t$, let $x_{ij}(t)$ be the allocation bit. A feasible state obeys

$$
\sum_i x_{ij} \le c_j,\qquad
\sum_{j\in J_k} x_{ij} \le 1,\qquad
\sum_{j:p\in P_j} x_{ij}\le 1.
$$

Here $J_k$ is the section set for course $k$ and $P_j$ is the set of occupied periods. The hidden state also contains each cache and login flag, policy memory, student styles, server availability and the event queue. Simultaneous calendar times use a deterministic pseudorandom tie key and then a sequence number. Independent keyed draws for seat, turn and event type align exogenous randomness within a pair. Altering a policy can change event counts, queues and later behaviors. It cannot force the other students to follow an identical trajectory.

## 2 · Public observation and action contract

The [exact system prompt](../crc_arena/instructions.txt) receives one clock-specific line. The model gets an allow-listed JSON observation. The clock, current login flag and last response are current. Holdings and seat counts come from the last successful snapshot. The first snapshot is the opening board and all seats are free. A successful server response can already be stale at receipt.

| Field | Meaning |
|---|---|
| `t`, `deadline`, `snapshot_at` | Simulated milliseconds, all relative to opening |
| `online`, `last`, `held` | Current session flag, latest status and cached section IDs |
| `courses` | Records of id, name, course weight |
| `sections` | Records of opaque id, course, slots, cap, min_size, cached free count |
| `preferences` | Five public penalty weights, common to both entrants in that world |

Send one raw JSON object. The only valid shapes are `{"op":"add","id":"S1234"}`, the analogous `drop`, or an object containing only `op` set to `login`, `sync`, `wait` or `finish`. A drop does not reserve its replacement. There is at most one outstanding action per seat. Waiting does not refresh the snapshot. Finish stops decisions irrevocably. A disconnected student must log in to obtain a new snapshot before another transaction.

The generator, prompt and scoring are public. Seeds, named regime, outage windows, tie keys, other holdings, settlement and post-game opportunity counts never appear in the live API. Structural information may still reveal the likely regime. Arbitrary session history across games and joint play between endpoint operators are out of scope. The protocol for participants forbids private evidence, future events and earlier legs. There is no sandbox against a dishonest host.

## 3 · Clock, process and failure semantics

1. The arena accepts events only in $[0,30000)$ ms. At a decision the policy receives that time's private view. Submission occurs after its charged cost. A last decision can cost more than the remaining budget and never arrive. Its charge is still recorded.
2. In the primary fixed track all evaluated players pay 300 simulated ms per action, including wait, finish and invalid output. A configurable fixed cost defines a separate sensitivity condition. Equal cost removes most machine-speed effects but permits arbitrarily expensive internal planning, subject to the connector limits.
3. With `--wall` the charge is the observed blocking policy call duration rounded up to milliseconds, at least one. For API calls this includes bridge, serialization and network overhead. Process creation is outside the timed block, though first-call startup may remain. The simulator runs calls sequentially and schedules their effects by simulated timestamps. This is a latency-sensitive systems track, with no guarantee of concurrent real-world serving. Never pool its results with fixed costs.
4. Waiting takes an extra 500 ms. Invalid syntax, unknown section IDs and session-incompatible commands take an extra 250 ms without entering the queue. The invalid counter measures these rejected decisions. A well-formed request for a full, conflicting, duplicate or unheld section can instead fail at the server.
5. One-way submission takes a uniform integer 40–140 ms, plus 650–1,800 for login. The single serial server processes requests in arrival order, at the regime's service time. A request in a blackout or random downtime cannot change the allocation. Otherwise the server applies it atomically against then-current availability.
6. Reply delay is 50–190 ms. A lost acknowledgement or downtime produces the same timeout, with an extra 700 ms, the old cache and a disconnected session. A write may have succeeded. Relogging resolves the ambiguity. A transaction committed before close counts even if the reply arrives too late.
7. At 30,000 ms, occupied sections with enrollment strictly below the public minimum are removed simultaneously. Equality survives. There is no appeal or subsequent repair.

## 4 · World generator and splits

Nine courses require 25 periods in total. Each weekday has twelve indexed periods. Slot 0 is Monday period 1, slot 83 is Sunday period 12. Core counts by course BIO, MAT, ORG, ANA, DATA, POL, HCM, SKILL, AI are 2, 3, 2, 3, 4, 5, 5, 5, 1. BIO uses two separated blocks. AI usually occupies one Sunday period with capacity 36. Other classes occupy consecutive periods in a half day. Two core SKILL sections have a minimum near 65% of capacity. Section identifiers are shuffled independently. Rejection sampling requires at least one nonconflicting full timetable using only unrestricted sections at opening. This favors easier boards and guarantees neither joint feasibility nor acquisition.

| Track | Group | What varies |
|---|---|---|
| Core | calm | Ample capacity and gradual arrival |
| Core | scarce | Mean supply below demand |
| Core | rush | Dense start and more fast opponents |
| Core | outage | Blackouts, dropped replies and disconnections |
| Core | churn | More intentional releases |
| Core | shift | Students switch to fast behavior as the market progresses |
| Transfer | compressed | More weekday congestion and altered section counts |
| Transfer | mixed | Unequal capacities, new preferences, flexible placement of AI |
| Diagnostic | threshold | Four SKILL sections require full or near-full enrollment, one has no minimum |

Background students use fast, anchor, scarcity, first-available or randomized tactics. Each can release a held section at most once. The exact numeric regime table, distributions and time windows are in [worlds.py](../crc_arena/worlds.py) and [engine.py](../crc_arena/engine.py). They represent assumptions. Transfer tests a published distribution shift and is no longer a hidden holdout. Threshold deliberately changes several parameters, so between-group differences cannot identify the causal effect of the minimum alone.

Development runs have public seeds. A blind evaluation draws new cases on a private judge after freezing policies. A public seed, a released audit, a prior pilot or a case handpicked for replay must never be described as a secret test. Fresh seeds protect case contents but do not test generalization to unknown generators. A stronger future test needs a separately authored, unreleased world family.

## 5 · Objective and interpretation

Course weights in the order above are 3,3,3,2,2,1,1,1,1. The denominator is 17. A complete timetable covers all nine courses **after** cancellation. Weighted coverage $C$ is the held course weight divided by 17. Let $F$ be the completion indicator.

Quality $Q=1-\sum_k w_k p_k$ is clipped to $[0,1]$. Each penalty is also clipped. Early counts days using a first or second period divided by three. Late counts days using an eleventh or twelfth period divided by three. Overload is the sum of daily periods above six divided by six. Gap counts empty periods inside each day's occupied span divided by eight, including lunch. Days counts active days above three divided by four. The generator varies public weights across worlds.

Compare the terminal tuple $(F,C,FQ)$ lexicographically, rounding $C$ and $FQ$ to twelve decimals. A win earns 1, a draw 0.5 and a loss 0. Two incomplete schedules of equal coverage tie. A prettier incomplete timetable cannot win on Q. This is a **per-leg** priority. Averaging points across legs can still favor an agent with lower completion.

- **Competition** uses A's mean point share against B. Publish W/D/L alongside it.
- **Student assistance** uses both completion rates and the paired difference A minus B. Report weighted coverage and realized quality $FQ$ separately. Mean Q among completions is conditional on who succeeded and can be selection-biased.
- **Reliability** is the fraction of worlds in which that player finished every leg across both seats and all repeats. State the repeat count.
- **Cost and process** include counted actions, invalid decisions, simulated timeouts, full attempts, time charged, lost enrollments, model calls and partial usage totals. A connector fault invalidates comparisons. Missing token telemetry is unknown.
- Scores rank a particular pair within a track. They do not imply an absolute ordering across opponents. Prevent claims of universal dominance from one favorable match.

## 6 · Paired uncertainty

Within each world average the two seats and all repeats. Within each track average world means within group and give each included group equal weight. Incomplete subsets are identified. The reference design balances counts within a track. Report the six-group Core as primary only if all six are present.

Percentile intervals resample **worlds within groups** with replacement, retaining both entrants, both legs and all repetitions together. The implementation uses 4,000 draws with seed 731. At fewer than ten worlds per included group the interval is omitted. The threshold is a display convention, not a power calculation. Constant samples can yield a degenerate interval. Estimates assume independent world draws within each stratum. They do not cover provider drift, protocols chosen after inspection, simultaneous comparisons or variation across universities.

## 7 · Post-game feasibility

For a seat holding $H$, let $\mathcal{P}$ contain the clash-free timetables with exactly one section of each course. For a current server snapshot with free counts $f$,

$$
\Omega(H,f)=|\{P\in\mathcal{P}: H\subseteq P,\ f_j>0\ \text{for all}\ j\in P\setminus H\}|.
$$

The judge enumerates full timetables once per monitored leg, orders them by quality and indexes the sets containing each section as bit vectors. A held section can be full. The safe subset also requires $c_j-f_j+\mathbf{1}(j\notin H)\ge m_j$ for every selected section. A critical section is unheld, has one free seat and occurs in every surviving plan when $\Omega>0$. Best Q ignores minima. At settlement $\Omega$ is the final completion bit.

These are structural snapshots, not forecasts. A successful addition naturally narrows the set. Zero can reverse after a release or repair. Even one remaining seat may be uncontested when every other student already holds that course. The post-game CSV records pre-close transitions from positive to zero by actor, returns from zero, time in critical states, successful writes with lost acknowledgements and final cancellations. Attribution identifies the event changing feasibility, not the sole cause. The clock and minimum can still prevent success with many apparent options. An entrant that has finished may no longer act on such options.

## 8 · Scope limits and disconfirmation

There are no observed student traces, real registration credentials, CAPTCHA solving, real portal traffic, credit limits, priority cohorts or coordinated swaps. Students share requirements. Background reactions follow a small scripted family. No evidence here establishes external validity, human realism, model identity, an industry certification or contamination-free model training.

A useful test should separate baseline strategies, respond to congestion, preserve points under matched self-play reversals and penalize canceled classes at the exact boundary. The release includes paired controls and negative tests. If a richer independent generator reverses the rankings, publish that reversal. If repeated trials show saturated scores or negligible opponent effects, revise the track and issue a new version. For practical student assistance the completion metric has priority even if competitive points favor a different agent.
