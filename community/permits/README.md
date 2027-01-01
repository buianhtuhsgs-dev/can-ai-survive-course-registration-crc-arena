# Permits

Generated CRC Arena task · API 1 · development only.

With the project installed, run these commands inside this directory.
Review Python files before executing them. Use a new result directory for each run.

    python3 test_task.py
    python3 -m crc_arena.tasks check task.json --trust-engine engine.py
    python3 -m crc_arena.tasks run task.json first spend --public-seed 7 --out runs/demo --trust-engine engine.py
    python3 -m crc_arena.tasks verify runs/demo --trust-engine engine.py

## Before submitting

- Define the target capability and a failure case that would disprove success.
- Document observations, permitted actions, hidden information and scoring.
- Write one hand-checked result, one boundary test and one information leak test.
- Compare at least two baselines and disclose saturated or impossible cases.
- Record limitations, provenance and licensing. Bump the task version for rule changes.
- Submit source and public examples only. Keep private seeds and credentials out.

## Worked control

This bundled example keeps the starter rules. Each player receives ten tokens. Five permits are assigned by simultaneous sealed bids. Every bid is spent, and a seeded fair coin resolves ties. An invalid bid counts as zero. Neither player sees the other bid. Success requires a strict majority. Remaining ties compare wins and then unspent budget. The first policy bids one per round. The spend policy divides the remaining budget evenly, bidding two each time. This guarantees a 5–0 outcome in this configuration. The example is a conformance check. It cannot distinguish competent agents reliably.

The runner controls paired seeds, clock and score comparisons. The engine owns the bid rules. See the root MIT license.
