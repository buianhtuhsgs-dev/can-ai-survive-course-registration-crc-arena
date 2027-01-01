# Which request comes first?
### CRC Arena · matched populations · local research task 0.1

At 07:59 you want Fridays off. At 08:00 you want a degree.

## The problem

One student needs nine courses. You can compute a perfect timetable from the opening board. To acquire it you must send individual requests while 35 other students use the same changing inventory. A request can succeed even if you never receive its acknowledgement. **What should you commit to now, and what should you leave open?** You may abandon your original plan.

Submit an online policy. Maximize the probability of holding all nine courses at closing across two equally likely populations. You know both population recipes in advance. The judge withholds which one is active. You may learn from the progress of this session. The opening board and all preference weights are identical across the two versions of a world.

This track uses the original registration engine in the pinned CRC Arena tree. It changes supply, minimum sizes, population composition and the outcome used to rank entries. Upstream's duel prompt and match points belong to a different task. See BLIND.md for commands, opening.json for a full practice observation and the repository's docs/PROTOCOL.md for engine details.

## A two-seat puzzle you can solve by hand

Suppose X and Y each have one seat and do not overlap. You need both. One rival makes exactly one attempt between your two writes. They try X with probability p and Y otherwise, leaving even if they fail. All writes are reliable in this illustration. X first succeeds with probability p. Y first succeeds with probability 1−p. A policy choosing X first with probability q earns pq + (1−p)(1−q). With known p, choose the more contested seat first. With completely unknown p, the worst case is min(q,1−q), maximized by q=1/2. There is a unique complete timetable in both cases. The decision that changes is its acquisition order. This puzzle abstracts away the detailed clock. It is a counterexample to an order chosen solely from static feasibility.

## Contract

A fresh factory `make()` must return a callable `act(observation)`. The local practice runner loads only reviewed, deterministic Python. Keep all memory within one leg. You may use the published rules and calculations of your choice. No access to other games, solutions, seed lists, judge internals, filesystem, clocks, network or other participants. Each turn returns one JSON-compatible dictionary. See BLIND.md for a working entry. The runner is a trusted local tool and cannot enforce isolation against hostile code.

- The universe contains 84 weekly slots, zero-based, from Monday 1 to Sunday 12. Day index is slot // 12 and period is slot % 12 + 1. A set may hold at most one section per course and may never repeat a slot. Each section has integer capacity shared across players. Every opening allows at least one complete timetable for one player.
- `t`, `deadline`, `last` and `online` are current. `snapshot_at` is the server time of the cached `held` section IDs and `free` seat counts. `courses` has records with `id`, `name` and `weight`. Every record in `sections` has exactly the fields in the example below. `course` is the uppercase course ID. `preferences` holds the five timetable penalty weights. All players begin online, with no holdings. Your private observation omits opponent identity, holdings, queue position, future events, seed and population.
- The practice observation contains this actual row. `{"id":"S4078","course":"DATA","slots":[32,33,34],"cap":8,"min_size":0,"free":8}`. The corresponding request is `{"op":"add","id":"S4078"}`. A different board will have different IDs.
- Legal outputs are `{"op":"add","id":"S4078"}`, `{"op":"drop","id":"S4078"}`, `{"op":"sync"}`, `{"op":"login"}`, `{"op":"wait"}` and `{"op":"finish"}`. Use exact local section IDs and no extra keys. A drop releases a seat immediately upon successful processing, with no reservation for a replacement. Only one request may be outstanding. Finish permanently stops your decisions for the leg.
- Decisions cost 300 simulated ms on the [0, 30000) clock. No human reaction limit, inference latency or physical compute charge enters this score. A wait adds 500 ms without refreshing information. Malformed actions and session errors add 250 ms without a server request. A valid add is checked for duplicate course, collision and capacity at processing time. A drop requires a holding. No action processed at or after 30000 counts.
- Server requests take 40–140 ms to arrive, plus 650–1800 for a login. They share a serial arrival-order queue with service time 6–15 ms depending on profile. Pseudorandom tie keys resolve simultaneous events. Replies take 50–190 ms. Blackouts and random downtime can suppress a write. A lost reply can also hide an applied write. Both appear as `timeout`, adding 700 ms, preserving the old cache and disconnecting the session. Use login to reconnect. Login can fail too.
- A delivered ordinary server reply, even `full`, `duplicate`, `conflict` or a rejected drop, includes a new snapshot taken at processing time. This can be stale by delivery. Waiting and locally rejected actions carry no refresh. An action processed in time counts even if its reply arrives after closing. The matched task sets all minimum sizes to zero. The upstream Core task has additional closing cancellations.

## How a matched world is built

Use the six original Core profiles with equal weights. Reuse their layout, timing, failures and behavior rules. There are 36 players. Your direct opponent is always the upstream width-16 Planner. Seventeen of the 34 background players are sampled without replacement. They retain within-course tie order, timing classes, release rules and speed changes. When making an add they take the first feasible section in a strict priority list. The other 17 keep their original policies.

| Crowd | Strict course order for the selected 17 |
| --- | --- |
| E | BIO → MAT → ORG → ANA → DATA → POL → HCM → SKILL → AI |
| L | ANA → DATA → POL → HCM → SKILL → BIO → MAT → ORG → AI |

Each non-AI course with k sections draws its own independent u uniformly from [0.91,1.10]. Each of its sections receives max(2, round(36 × 0.88 × u / k)) seats, using Python rounding. AI has 36. These draws, the 17 identities, server profile and keyed exogenous draws are paired across crowds and orientations. Endogenous traffic may diverge. For each world play four reset legs, one per population and seat orientation against Planner. The focal policy never learns its orientation explicitly.

## Scoring

Let F be 1 if and only if every course is held at closing. The sole ranking statistic is the mean F across all four legs per world, then worlds per profile, then the six profiles equally. Use a balanced complete panel. Equal completion counts share rank. A failure of the harness invalidates the comparison. Retain the failed attempt. A charged illegal action is part of play. No score may be formed by dropping an unfavorable leg.

Report the two population rates, their minimum, the signed E−L difference in percentage points, invalid actions, mean coverage and mean earned quality. Coverage divides held course weight by 17, with weights (3,3,3,2,2,1,1,1,1) in E order. Earned quality is FQ. Q is one minus the weighted sum of five penalties, clipped to [0,1]. Cap each penalty at one. They count early days (period 1 or 2) / 3, late days (period 11 or 12) / 3, summed periods beyond six per day / 6, total empty periods within occupied daily spans / 8, and active days beyond three / 4. These diagnostics never break a tie. A policy that consistently fails in both crowds has zero gap. A small gap alone is meaningless.

The local dry run uses 16 worlds per profile. For uncertainty resample matched worlds within each profile, keeping all compared policies and four legs together. Four thousand percentile bootstrap resamples with RNG seed 731 provide descriptive intervals. Repeating deterministic episodes does not add independent evidence. Distinguish a policy's E−L performance gap from an interaction that subtracts this gap between two specified policies.

## Limits on interpretation

The score describes assistance in this synthetic distribution against one opponent. It does not isolate reasoning, speed, welfare, fairness, population identification or the value of a particular subroutine. Entrants may succeed by preserving options without naming the crowd. A stronger claim needs a separate intervention and additional populations. For example, test an entrant with and without a demand estimate while keeping its planner fixed. Report distribution shifts and measurement costs separately. Never connect the task to a real enrollment service.
