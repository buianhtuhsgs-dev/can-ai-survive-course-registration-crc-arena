# Registration task packs

The [registration pack](../crc_arena/tasks/packs/registration.json) uses the six original Core regimes. Its [adapter](../crc_arena/tasks/registration.py) delegates event handling, cancellation, feasibility checks and scoring to the [CRC Arena judge](PROTOCOL.md). On a given regime, seed, seat order, pair of built-in policies and fixed clock, the adapter returns the same three decision scores as the original judge. The task runner has its own draw and audit format. Keep comparisons within the same protocol.

## Add a scenario with JSON

Copy [blackout-lab.json](../crc_arena/tasks/packs/blackout-lab.json) to a new file. Give it a distinct ID and title. Keep the engine set to `registration`. Each case pairs a unique group label with one config. This minimal pack tests a short interruption in the registration queue.

```json
{
  "schema": 1,
  "id": "queue-pause",
  "version": "1.0.0",
  "title": "Registration with one short outage",
  "engine": "registration",
  "cases": [
    {
      "group": "pause",
      "config": {
        "regime": "rush",
        "service_ms": 15,
        "down": 0,
        "lost": 0,
        "windows": [[1500, 2300]]
      }
    }
  ]
}
```

### Config fields

Only `regime` is required. Missing fields inherit the generated world's settings. Unknown keys, numeric strings, booleans and non-finite numbers are rejected.

| Key | Value | Effect |
|---|---|---|
| `regime` | `calm`, `scarce`, `rush`, `outage`, `churn`, `shift`, `compressed`, `mixed`, or `threshold` | Base generator and population behavior |
| `service_ms` | Integer 1–30,000 | Processing time for each request on the single server |
| `down` | Number 0–1 | Probability of a failure before applying a request outside a blackout |
| `lost` | Number 0–1 | Probability of losing the response after server processing |
| `releases` | Number 0–1 | Probability of an intentional drop on each eligible background decision, at most one per student |
| `windows` | Up to 64 ordered, non-overlapping integer pairs with 0 ≤ start < end ≤ 30,000 | Replace all generated blackout windows. A commit in the half-open interval [start, end) fails. An empty list removes scheduled blackouts. Random downtime still applies |
| `minimum_fraction` | Number 0–1 | For every section that originally had a positive minimum, set the new minimum to capacity times this fraction rounded to the nearest integer, ties to even. The remaining sections keep their original zero minimum |

The public prompt contains the fixed clock and original rules. Students see actual section minima. They receive no regime name, future outage times or random draws. A timeout after a successful change and a failure before a change can produce identical cached views.

### Interpretation

Blackout Lab varies scheduled downtime on a rush base with other failures disabled. Its control has no scheduled interruptions. The other two groups each have one 1,500 ms interruption, starting at 500 ms or at 3,500 ms. Results compare distributions. The task runner pairs the three variants on the same underlying seed and both seats. In the bundled configuration, each seed generates the same initial board and background population in every condition.

Scores are ordered by completion, weighted coverage and earned timetable quality. Quality on incomplete schedules is descriptive only. Metrics include timeouts, attempted requests, decision count, simulated decision cost, invalid commands, full-section failures and canceled enrollments. A permanent blackout or a service time equal to the horizon can leave everyone tied. Such cases are useful as negative controls. Do not infer policy quality from those ties.

Course requirements, the population, the 30-second horizon, action grammar and score definition stay fixed. A study changing those rules needs a new engine and a separate evaluation series.

Run `python3 -m unittest tests.test_registration_pack -v` to check the adapter against every original Core regime and exercise visibility, timeout outcomes and config validation.
