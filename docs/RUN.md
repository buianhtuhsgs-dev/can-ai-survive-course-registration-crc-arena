# Running an evaluation

Use Python 3.11+ with assertions enabled. The reference environment for released results is CPython 3.12.16 on Linux. From the repository root, run `python3 -m crc_arena --help`. No network access, API keys, GPU or package installation is needed for the scripted games. The test suite opens temporary local loopback sockets. On Windows substitute `py` for `python3`. Choose a new output directory each time.

## Offline starting point

```bash
python3 -m unittest discover -v
python3 -m crc_arena demo
python3 -m crc_arena duel anchor planner --cases 2 --groups rush outage --public-seed 42 --out runs/first --audit
python3 -m crc_arena report runs/first --json
python3 -m crc_arena verify runs/first --diagnostics runs/first/paths.csv
python3 -m crc_arena replay runs/first --board 0 --repeat 0 --seat 1 --out runs/first/leg.html
```

Open the HTML locally with JavaScript enabled. The viewer is bilingual and offline. Its states reflect the server, which may be ahead of the cached player views. It shows foreground events and selected background changes, including closures, seat reopenings and diagnostic changes. It omits background updates without a displayed effect, idle spans and requests still in flight at the deadline. Playback steps through events at a fixed display interval. The timestamps are the simulated clock. The three indices are zero-based. Seat means A's seat.

## Choosing an entrant

All built-ins start fresh every leg and see only their own observation. An observation-only function in the judge process is appropriate for **trusted** scripts. Do not import third-party contestant code into the judge.

| ID | Decision rule | Expected weakness |
|---|---|---|
| random | Pseudorandom legal add, fixed internal RNG initialization | Ignores schedule planning |
| first | First legal add in observation order | Section permutation sensitivity |
| anchor | BIO, MAT and ORG first, then the remaining courses, using partial Q | Earlier choices can remove all extensions. This interprets a student's heuristic, without reproducing a person |
| adaptive | Weighted scarcity and one-step flexibility | Local checks miss joint feasibility |
| static | Exact Q maximizer on the initial structural board, then anchor fallback | Ignores future contention and minima in its initial plan |
| planner | Width-16 beam search and limited repair | Search can prune feasible paths |
| support | Count live full plans and prioritize constrained courses | Counts correlated options separately |
| reserve | Weight plans using quality, remaining supply and observed depletion | Optimizes a heuristic risk proxy |
| repair | Reserve plus up to two intentional drops | A release can be irreversible |
| hybrid | Repair plus a stronger preference for plans within 0.035 of peak surviving quality | More vulnerable to closure of the best plans |

These are reference competitors. The static optimum is only an upper bound on the quality of any full timetable for the opening board. It is not a future-aware player or an upper bound on head-to-head points.

## Private draw and independent timestamp

A one-step duel with no public seed draws fresh worlds. For an independently auditable comparison split preparation from execution. This offline example uses no API calls.

```bash
python3 -m crc_arena duel hybrid repair --groups calm scarce rush outage churn shift --cases 25 --seal --out runs/sealed
```

Before any play, give **only** the printed SHA-256 commitment and public experimental protocol to a timestamped third party. Keep the folder on the private judge. Record the digest in the shell variable `PLEDGE` from that independent record. Use the same code and Python build.

```bash
python3 -m crc_arena launch runs/sealed --expect "$PLEDGE" --jobs 4
python3 -m crc_arena verify runs/sealed --expect "$PLEDGE"
python3 -m crc_arena report runs/sealed
```

The manifest includes cases, entrant identifiers, the clock, repeat count, audit flag, Python version and fingerprints of the prompt, game, reference policies, connector, CLI, analysis and replay logic. The commitment is the SHA-256 of its sorted, compact JSON encoding. A successful launch removes the private duplicate after writing the reveal. The marker prevents accidental relaunch in place. Retain failed runs. Source edits invalidate prior runs on the edited checkout. Use the exact release for verification. Never include test credentials, `private.json`, current runs or pending views in a public repository.

The local digest detects accidental changes. It cannot prove when the organizer selected the cases, authenticate a model, certify an endpoint's settings, or prevent the organizer from discarding unfavorable runs. An independently recorded pledge and an operator separate from contestants address different risks.

## Connect a language model

The bundled organizer client sends non-streaming JSON POST requests with `model` and `messages` and reads `choices[0].message.content`. It accepts a full HTTPS URL, or HTTP only on loopback. It sends no tools, custom sampling parameters or automatic retries. Provider defaults may change, so record and pin them externally if possible. Do not assume all services implement this contract.

For A set `CRC_A_URL` to the complete endpoint and `CRC_A_MODEL` to the stable model ID. Provide `CRC_A_KEY` through a secret manager or protected environment if a bearer token is required. For a second model set the corresponding B variables. The example below expects an **already running** compatible local server. The `--seal` command makes no calls. Launching with a paid endpoint spends provider credits.

```bash
export CRC_A_URL=http://127.0.0.1:8000/v1/chat/completions
export CRC_A_MODEL=my-local-model
python3 -m crc_arena duel model planner --groups rush --cases 1 --out runs/model --seal
```

Launch only after setting a spending limit and recording the printed digest in `PLEDGE`. Then use `python3 -m crc_arena launch runs/model --expect "$PLEDGE"`. Replace `model planner` with `model model` for two configured endpoints. Use a separate run with `--wall` to measure serving latency. Actual execution of an LLM can take minutes even if the simulated horizon is 30 seconds.

A fixed 300 ms match has at most 100 decisions per player per leg. For one model on one world with two legs the loose upper bound is 200 model calls. Multiply by groups, worlds per group, repeats and model seats. Wall mode has a different bound. There is no built-in monetary cap. Start with one practice world and enforce the limit at the provider.

Each seat has a fresh client process with only its own endpoint variables. Previous turns are compacted to dynamic fields and normalized past actions. The latest observation is complete. A malformed model response inside a valid envelope incurs a charged invalid action. Tool requests are unsupported. Network, configuration or broken provider envelopes invalidate the comparison. Read timeout is 45 real seconds and the outer connector waits up to 60 seconds. The runner stops further boards after the affected block. A partial run leaves an abort record. No automatic retry replaces a failed leg. Record any later attempt separately.

## What to verify

- `report` checks source and manifest fingerprints, unique coordinates, group balance, paired design, score consistency with terminal holdings and basic telemetry constraints. `--json` returns full values.
- `verify` reconstructs the event stream. It regenerates scripts and uses recorded actions for model seats. Fixed costs must match. Wall durations are taken from the recording. With an audit, observed states, commits and settlement must match the simulated trace. It never queries a model.
- `duels.csv` contains both terminal schedules, all scoring fields, counters and match points. `audit_BOARD_REPEAT_SEAT.json` contains normalized decisions, private observations of **both** seats, charges, server outcomes and settlement. Audits are mandatory for model and wall runs. Release them only after all corresponding tests end.
- Token counts include only responses that provide both counts. Compare `metered_calls` with `calls`. Zero metered calls means unknown cost. No API keys or endpoint URLs are written into the judge manifest. Sanitize custom model identifiers before use.
- `verify --diagnostics NEW.csv` reconstructs opportunity counts for all legs. These are retrospective measurements. A separate option to inspect a single leg is `replay`. Neither command overwrites an existing output file.

## Trusted text relay

For a supervised demonstration without an API, run `python3 -m tools.manual runs/table --label Guest --against planner` and keep its terminal open. An operator uses `python3 tools/move.py runs/table/one` to display the first private view. To forward one reply use `python3 tools/move.py runs/table/one '{"op":"wait"}'`, substituting the actual raw reply. The tool displays the next view or DONE. For PENDING call again without an action. Use a fresh independent session with `runs/table/two` after the first closes. Each step expires after five minutes. The fixed 300 ms costs are simulated.

Only send the session its private view. The operator owns the filesystem. The tool is a file-based relay for cooperative demonstrations and provides no sandbox. The two sessions may differ in hidden runtime settings, exact model build or available context. Keep these comparisons out of an endpoint leaderboard. The [bundled example](../examples/relay) includes both logs.

## Reproduction

```bash
python3 -m tools.panel examples/panel --verify --jobs 4
python3 -m tools.study runs/regenerate --jobs 4
python3 -m tools.study examples/study --verify --jobs 4
python3 -m tools.ablate examples/study/hybrid-repair-300 --jobs 4
python3 -m crc_arena verify examples/relay
```

The study command checks the case list, summary, all five pair/clock combinations and the opponent control. The optional opportunity CSV for Repair against Planner is regenerated using `python3 -m crc_arena verify examples/study/repair-planner-300 --diagnostics runs/paths.csv` in an existing output directory. For full precision, use the recorded Python version. Floating-point or random library behavior on other builds may differ. The historical release has its own judge under `archive/rc1`.
