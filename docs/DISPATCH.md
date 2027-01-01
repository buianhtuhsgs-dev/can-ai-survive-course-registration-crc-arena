# Parcel Dispatch · a second task family

Two couriers start at (2, 2) and compete for the same jobs on a 5 × 5 city grid. Each delivery changes the courier's starting point for the next decision. The [engine](../crc_arena/tasks/dispatch.py) contains the game rules and three baseline policies. The [pack](../crc_arena/tasks/packs/dispatch.json) defines three arrival patterns. Both use the task runner's shared interface for paired games, audits and reporting.

## Change the demand pattern

Copy the pack, assign a new ID and title, and keep the engine set to `dispatch`. Each group's config takes exactly these four integers.

| Field | Bounds | Meaning |
|---|---:|---|
| `waves` | 1–12 | Number of equally spaced releases over 24,000 ms, beginning at zero |
| `batch` | 1–6 | Number of orders per release |
| `window_ms` | 1,000–24,000 | Time from release to delivery deadline, capped at shift end |
| `target` | 1–16 | Deliveries per courier required for completion, at most total released supply |

The bundled groups are steady demand, express deliveries and bursts. They differ along multiple dimensions. For a single-factor experiment, keep the other fields fixed and check whether comparisons share the same world seeds.

## What the courier sees

Each observation contains the simulated time `t`, shift `deadline`, fixed `step_ms`, `target`, current `position`, `delivered` count, total `value`, `last` status and current `orders`. A visible order gives its ID, pickup, drop, value, absolute due time and trip duration from the courier's present position. Pickup and drop are distinct random cells, and value is a random integer from 2 to 14. An order appears when released and disappears upon reservation or expiry. Future orders and the other courier's position and score stay hidden. The target and observed releases can hint at the group.

Use one action per decision.

- `{"op":"take","id":"P1234"}` requests an order that was visible at decision time.
- `{"op":"wait"}` defers the next observation.
- `{"op":"finish"}` ends the shift voluntarily.

Every action consumes `step_ms`. At a shared timestamp the judge resolves incoming requests before issuing new observations. Earliest feasible reservation wins. A seeded coin toss orders simultaneous requests. A delivery consumes 250 ms plus 300 ms per Manhattan grid step via pickup to drop. It is committed only if the trip can finish by the order's due time, including equality. No new reservation can start at or after 24,000 ms.

For example, a package picked up at the starting cell and delivered one step away costs 550 ms of travel. At time zero with a 300 ms decision cost, a due time of 850 ms permits delivery and 849 ms does not. A successful delivery updates the courier's position and totals before the next observation. Waiting, a malformed or invisible request, a missed deadline or a lost race adds a 500 ms retry delay. At 300 ms per decision a model gets at most 30 calls per seat per leg.

## How to read scores

Compare `[complete, value, delivered]` lexicographically, highest first. A courier who reached the target beats one who did not. When both succeeded or both fell short, total value breaks ties before delivery count. Metrics also record decisions, charged decision time, travel time, waits, invalid requests, races lost and late attempts. A decision still in flight at shift end counts toward charged time but has no resolved outcome.

The `first` policy takes the first feasible order. `greedy` maximizes its value and prefers shorter trips on ties. `nearest` minimizes total trip duration and prefers higher values on ties. All three wait if no job looks feasible. None predicts new arrivals.

## Limits and checks

Supply bounds alone cannot guarantee that either courier can meet the target. Short windows or large decision costs may force every player to fail. A cost of 24,000 ms or longer forces a draw with no deliveries and provides a cutoff control. Routes have deterministic travel times and no traffic, batching or cancellations. Interpret scores within this task family.

Run `python3 -m unittest tests.test_dispatch -v` for a concrete delivery, collision and cutoff controls, visibility checks, malformed actions, and deterministic generation across the bundled cases.
