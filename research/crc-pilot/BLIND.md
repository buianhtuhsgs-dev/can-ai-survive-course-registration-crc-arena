# Which request comes first?

Read TASK.md and opening.json for the complete participant contract and an actual opening. Choose a policy that completes all nine courses across two crowds. Can it stay effective in both when their opening screens are identical? The policy may use evidence from its own current trajectory.

From the root of the pinned CRC Arena source, use Python 3.12. Adjust the relative path to the supplement if needed.

```sh
python3 ../crc-pilot/blind.py early --seed 23
python3 ../crc-pilot/blind.py late --seed 23
python3 ../crc-pilot/blind.py repair --per-group 16 --record private.json
```

The first two commands are public smoke tests. With six worlds and twelve legs per crowd, Early completed 9 in E and 8 in L. Late completed 6 in E and 9 in L. Run with `--help` for the other policies. Omitting `--seed` draws a fresh panel. An optional new private JSON record saves the seed and results. For a paired comparison, reuse the same seed and group size for every fixed policy, in separate processes. Without a record, a fresh seed is discarded. Freeze policies and analysis before drawing evaluation cases.

## Enter a trusted Python policy

Put a module such as `entry.py` in the working directory, then run `python3 ../crc-pilot/blind.py entry:make --seed 23`. A minimal working example delegates to a built-in.

```python
from crc_arena.new_agents import new_agent

def make():
    policy = new_agent("support")
    def act(obs):
        return policy(obs)
    return act
```

The judge calls the zero-argument factory afresh for every leg. The callable receives only a private observation and returns one action dictionary under the repo's `docs/PROTOCOL.md`. Use only leg-local memory. A deterministic entrant is simplest. Declare and repeat stochastic designs separately. There is no wall-clock cap. Each decision costs 300 simulated ms.

## Design and reporting

Each of six Core profiles contributes the same number of base worlds. Each world has four legs in shuffled order, crossing both seat orientations against Planner with E and L. All four opening observations must match. Supply is 0.88 and section minima are zero. The same 17 of 34 background actors follow first-feasible section priorities in both arms. E prioritizes BIO, MAT and ORG before ANA, DATA, POL, HCM and SKILL. L reverses the blocks. Both lists are strict in the displayed order within each block. AI stays last. Within-course ties, original speed classes, releases and the shift mechanism are retained. The remaining 17 keep native behavior. The runner draws world seeds in a range disjoint from the published pilots, with new capacity and subset draws. This is a separate task panel.

Report each crowd's completion fraction, their equal-weight mean, the smaller of the two fractions and the signed E minus L difference in percentage points. The gap compares one policy across crowds. The dry run's interaction subtracts these gaps across two policies. Coverage and earned quality are unconditional means. Invalid counts are totals. Use paired worlds within each profile for uncertainty, keeping all four legs and policies together. The smoke test is too small for performance claims.

The observation excludes seeds, population labels and future events. An in-process Python entry can inspect the host or retain state across calls. Only run trusted code. This runner provides neither isolation nor a guarantee against prior exposure. A public competition needs a separate judge, isolated entrants, fresh sessions and an audit of the observation channel.
