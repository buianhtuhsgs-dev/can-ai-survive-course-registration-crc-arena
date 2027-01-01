# Checking the online event engine by batch reconstruction

From the upstream CRC Arena checkout at commit `7d2085f038ea2cf717f0a03fae4dd302be0acd4d`, place this folder adjacent to the checkout and use CPython 3.12.16 with assertions enabled.

```sh
python3 -B ../crc-event-check/event_check.py --jobs 5
python3 -B ../crc-event-check/mutation_check.py
```

Each command prints JSON matching the corresponding summary file. The checks run offline with the standard library. They read the local upstream repository and do not alter its files.

## Scope

The primary check reruns all 225 public worlds from the original Hybrid versus Repair experiment at 300 simulated milliseconds per focal decision. Both orientations of all nine profiles are retained. This panel exercises the original minimum-size rules. It differs from the matched-populations experiment.

An observer records intended sends and resulting transitions for every actor. Starting with the world's parameters, the original opening layout, the intended sends and the decision/session records, a second implementation reconstructs each transaction. It independently derives network delays, sorts arrivals by the specified tie key and calculates each serial completion via a prefix maximum. If the kth arrival has time t[k], service time is d and numbering starts at one, completion is k × d + max over j ≤ k of (t[j] − (j − 1) × d). This batch procedure does not call the online engine's transition methods.

The checker represents occupancy as sets of actors by section and checks incompatibility using intersections of occupied periods. It reconstructs server responses, cached dynamic snapshots, the cutoff and simultaneous cancellations, then compares all terminal holding sets. Runtime assertions abort on discrepancies. The six negative controls modify one recorded field at a time in the first listed leg with a cancellation and at least one timeout. The clean records must pass before and after these interventions.

## Boundaries

The checker shares the upstream scenarios, interpreted commands and initial decision times. It uses the same specified key convention and Python pseudorandom number generator. It checks all subsequent decision times against reconstructed replies. It does not regenerate agents' choices or initial profiles, contest the choice of random distribution or validate human behavior. It checks observed paths, without exhaustive state coverage or formal verification. Both implementations may share the same error in interpreting the specification.

A processing event includes service outage attempts and rejected requests. A successful write means an applied add or drop before settlement. The count of successful writes with lost acknowledgements refers to the simulated loss draw, separate from replies due at or beyond the deadline. The count of delivered replies includes local responses to waits.
