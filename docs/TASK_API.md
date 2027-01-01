# CRC Arena task API 1

The RC3 distribution adds a two-seat runner alongside the frozen RC2 course-registration judge. Use `python3 -m crc_arena.tasks` or the installed `crc-tasks` command. The original `python3 -m crc_arena` command still identifies its own protocol as RC2. Use that command for the published registration pilots, measured latency, exact timetable diagnostics and HTML playback.

## File contract

The top level has exactly six fields. A self-contained data-only example follows.

```json
{
  "schema": 1,
  "id": "library-route",
  "version": "1.0.0",
  "title": "Two couriers at the library",
  "engine": "dispatch",
  "cases": [
    {"group": "normal", "config": {"waves": 5, "batch": 4, "window_ms": 7000, "target": 6}},
    {"group": "tight", "config": {"waves": 5, "batch": 4, "window_ms": 4000, "target": 6}}
  ]
}
```

- Use lowercase IDs and group labels matching `[a-z][a-z0-9-]{0,47}`. Built-in IDs are reserved for the original packs. For a variant choose another ID. Version uses three decimal integers without leading zeroes.
- A pack has 1–32 named groups. Exact duplicates of a canonical config are rejected. Check semantic duplicates yourself. Explicit defaults and omitted fields can describe the same world.
- Config is an object. Maximum pack size is 256 KiB both on disk and as compact ASCII-escaped JSON. Each engine checks exact field names, types and bounds. Unknown JSON fields, duplicate keys and nonfinite numbers fail validation.
- The runner accepts packaged names or an explicit JSON file path. Directory discovery looks one level down for `*/task.json`. It checks all built-in configurations. A custom entry is listed without execution. Its rules require an explicit trust decision.
- Use a new major task version for incompatible score or rule changes. Record new scenarios or generators separately. Preserve old sources and packs as immutable releases. The runner fingerprints exact engine source and canonical pack content as well as the human version.

## Trusted engine interface

An extension implements one Python module. The module's constants and four functions are the complete author interface. The [starter](../community/permits/engine.py) is standalone. [Dispatch](../crc_arena/tasks/dispatch.py) is a second independent implementation. Both can be read without knowledge of course registration.

| Member | Contract |
|---|---|
| `API = 1` | Integer interface version |
| `BASELINES` | Tuple of distinct lowercase policy names, excluding reserved `model`. Include at least two for a comparative submission |
| `SCORE` | Tuple of criterion names beginning with `complete`. Each criterion is maximized in tuple order |
| `validate(config)` | Raise ValueError on invalid input. Do not mutate the input |
| `prompt(config, step_ms)` | Deterministic public instructions. Describe observation, legal actions, timing, invalid moves, terminal condition and objective. Exclude hidden conditions |
| `policy(name)` | Return a fresh, deterministic callable from one private JSON object to one action object. Keep state within that leg |
| `play(config, seed, players, step_ms)` | Generate the world, deliver a private view to each actor as needed, apply timing and actions, resolve ties, then return two results in seat order |

The result may look like `{"score":[1,58,7],"metrics":{"invalid":0,"waits":2}}`. Both score and metrics must be finite numbers of magnitude at most 10¹⁵, excluding booleans. The first criterion must be 0 or 1. Metric keys must agree across both players, all legs and conditions. A score tie earns 0.5. The engine decides how to round close numerical scores. Define a tolerance by rounding inside the engine if necessary. Diagnostics do not break ties.

The runner supplies detached JSON views and normalizes malformed model output, oversized objects and deep nesting to `{}`. An engine must charge invalid actions and define a finite stopping rule. A private view is limited to 256 KiB, an action to 16 KiB, nested depth to 20 and a single seat to 30,000 decisions per leg. Each seat must receive at least one decision. In a custom engine, `step_ms` is a public fixed cost from 1 to 30,000. The engine must apply that cost consistently. Wall-clock timing and more than two evaluated seats are outside API 1.

The runner detects reserved fields such as `seed`, `regime` or `opponent_state` in views. This is a guard against accidents. Encoded clues, leaked instructions, equivalent alternate keys, side channels or unintended correlations still need human review. The engine author owns the information boundary. Do not inspect callbacks, closures, player memory, credentials or external state. Use local seeded random streams. Avoid system time, global RNG state, unstable set iteration and shared mutable globals.

## Pairing and uncertainty

`--cases N` draws N independent seed blocks. Every group gets the same seed within a block. The engine controls how a seed maps to a world, so a changed generator may still consume different random draws. Within each group, repeats and swapped seats share that world. Group order is shuffled per block. The first seat alternates by block, group and repeat. Policies and model histories restart every leg. The total is 2 × N × groups × repeats. The runner rejects exact repeated seed values.

Groups are balanced. It reports A's point share, W/D/L, each completion rate, A minus B completion, fractions of blocks where a player completed every leg, average diagnostics and known token totals. For the overall result, every group must be completed in both seats on every repeat for the all-legs indicator. The whole seed block stays together in 4,000 percentile bootstrap draws, random seed 731. Fewer than ten blocks withholds intervals. Intervals are descriptive for each comparison. Multiple comparisons, population realism and deployment drift require separate analyses. Never combine raw score vectors from distinct tasks.

## Private evaluation and a reserve set

Use the [reporting checklist](SUBMISSION.md). Prepare a fresh draw on a private judge. Make two independent commitments if a contingency set is needed.

```bash
python3 -m crc_arena.tasks seal dispatch greedy nearest --cases 30 --out runs/main
python3 -m crc_arena.tasks seal dispatch greedy nearest --cases 30 --out runs/reserve
```

Record both commitments externally and specify when the reserve may be opened, for example after a documented leak. The folders contain private seeds. Commitments identify the full planned design, including engine, prompt digests, inputs, entrants, cost, call cap and seeds. They do not guarantee honest timing, source custody or model identity. After recording the chosen commitment in `PLEDGE` use the following commands.

```bash
python3 -m crc_arena.tasks launch runs/main --expect "$PLEDGE"
python3 -m crc_arena.tasks verify runs/main --expect "$PLEDGE" --json
```

A launch requires the same Python version, source hashes and exact entrant names as its seal. It refuses to start twice in the same directory. Keep failed attempts and document the triggering reason. A reserve draw from the same distribution provides fresh instances. For an unseen task family use a separately designed and held-back engine. Report frozen task results individually.

## Models and trust

Use `model` in either entrant position. The optional connector follows the existing [endpoint environment variables](RUN.md#connect-a-language-model). The display model ID is required at sealing. URL and optional key are needed at launch. The task runner requires `--allow-model` on the actual run or launch. There is a default combined ceiling of 200 model requests, adjustable with `--max-calls` at preparation. This is an attempt cap, not a monetary limit. A small paid run can be expensive. Set a provider budget too.

```bash
python3 -m crc_arena.tasks seal dispatch model greedy --cases 1 --max-calls 200 --out runs/model
```

The code above prepares a match without making requests. Each call contains the task prompt, first observation and normalized action if present, up to seven subsequent recent observation-action pairs and the current observation. Each leg gets a fresh model object. Model sessions share the judge process. Only the public observations enter the request. Provider settings and remote memory remain outside the judge. Invalid assistant text consumes a decision. Network errors, unusable provider envelopes and budget exhaustion stop the run without a comparative score. Zero metered calls mean unknown token usage.

A custom engine is arbitrary Python. The JSON file cannot specify an executable path. Review source and use `--trust-engine path/to/engine.py` explicitly for check, run, seal, launch and replay. This opts into local execution with full operator privileges. It also applies when checking third-party results. Keep untrusted code off the judge. Review a single-file, standard-library implementation in isolation. Additional imports, files and network accesses are outside the engine fingerprint. An approved engine should perform no I/O, especially during verification.

## Evidence and replay

The runner flushes each leg to `legs.jsonl`. The row contains group and coordinates, results, normalized actions, a digest of each private observation and available usage. Only per-block counters and the current leg are needed in memory. `reveal.json` contains the complete pack and sealed inputs. `summary.json` contains per-group and overall estimates. `aborted.json` marks an incomplete comparison. Match folders can contain sensitive inputs. For a public release, use only synthetic examples and disclose data and retention policies.

Verification reads the sealed inputs, regenerates trusted baselines and public observations and uses recorded model actions. It verifies hashes, coordinates, scores, accounting constraints and recomputed reports. The built-in verifier never queries a provider. It cannot establish the provenance of the returned actions or independently measure reported token counts. Compact records omit full observations. For a forensic RC2 course trace and interactive HTML, keep using the original CLI.
