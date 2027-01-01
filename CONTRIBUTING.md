# Add a task to CRC Arena

[Hướng dẫn tiếng Việt](CONTRIBUTING.vi.md) · [Task API](docs/TASK_API.md) · [Worked results](docs/TASK_RESULTS.md)

A contribution starts as a self-contained directory under `community/`. It can stay in a separate repository. New tasks do not require edits to the frozen registration judge, a central registry or any published result.

## Choose the smallest change that tests the idea

| Goal | Start here |
|---|---|
| Change congestion, blackout timing or enrollment thresholds | [Registration JSON](docs/REGISTRATION_PACK.md) |
| Change parcel arrival patterns, time windows or targets | [Dispatch JSON](docs/DISPATCH.md) |
| Change the action space, observation model or scoring rules | [Standalone Python engine](community/permits/engine.py) |

From the project root, use Python 3.11+ and a new folder per run.

```bash
python3 -m crc_arena.tasks new late-wave --engine dispatch --out community/late-wave
python3 -m crc_arena.tasks check community/late-wave/task.json
python3 -m crc_arena.tasks run community/late-wave/task.json greedy nearest --cases 2 --public-seed 42 --out runs/wave
python3 -m crc_arena.tasks verify runs/wave
```

Change the generated title and one parameter at a time. Preserve the control configuration. State what would count against the hypothesis. Bump the version before comparing changed rules. Run `python3 -m crc_arena.tasks list --directory community` to discover local contributions without executing their Python files.

## Write a new engine

```bash
python3 -m crc_arena.tasks new ferry --engine custom --out community/ferry
python3 -m crc_arena.tasks check community/ferry/task.json --trust-engine community/ferry/engine.py
python3 -m crc_arena.tasks run community/ferry/task.json first spend --public-seed 7 --out runs/ferry --trust-engine community/ferry/engine.py
python3 -m crc_arena.tasks verify runs/ferry --trust-engine community/ferry/engine.py
```

The starter is a working sealed-bid exercise. It remains that exercise until you replace its rules. Run the small known-answer case before editing. Keep the engine in one reviewed Python file with standard-library imports. See the [API contract and trust boundary](docs/TASK_API.md). The generated test works with an installed distribution or the project root on PYTHONPATH.

## Submission checklist

1. Give the task a unique lowercase ID and semantic version. Describe the intended capability, time model, prior knowledge, observation fields, invalid moves and tie handling.
2. Add a hand-scored case and at least one edge case, visibility test, cutoff or cancellation control. Test abstention and malformed actions. Every trajectory must terminate.
3. Supply a weak and a stronger baseline. Report enough paired runs to expose saturation, unstable outcomes and differences across conditions. Keep development seeds public and reserve seeds private.
4. Document data provenance, redistribution rights and known shortcuts. Confirm the contribution can be shared under this project's MIT license. Leave credentials, private traces, build output and third-party restrictions out of the contribution.
5. Submit the task folder with its test and README. Include exact reproduction commands and a small example. For a new engine, request source review before anyone runs its code. Generated stubs are starting points, not scientific validation.

### Review policy

A pack is experimental until its results, privacy boundaries and feasibility have been reviewed. An engine with an unresolved information leak, ambiguous scoring or a trivial winning exploit should stay out of comparative reports. When an existing task changes, retain the prior version and a short migration note. Publish cross-task results as a vector of separate outcomes.
