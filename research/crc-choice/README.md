# Early and Late choice audit

This check covers the two focal policies used in the interaction contrast of the revealed synthetic trial. Each of 96 worlds contributes two policies, two populations and two seat orientations. The reference file `choice_summary.json` reports all 768 legs. The code is covered by the supplement's MIT license.

Run from the frozen CRC Arena checkout with CPython 3.12.16, assertions enabled and the sibling directories `crc-pilot` and `crc-choice`. Use `--pilot PATH` to locate the pilot elsewhere. The audit uses the standard library and the frozen local source. It prints to standard output and leaves the inputs unchanged.

```sh
python3 ../crc-choice/choice_check.py --jobs 4
python3 ../crc-choice/choice_check.py --negative-controls
```

The first command stops on any mismatch. Compare its JSON with `choice_summary.json`. The second runs a separate fault test on the first board. It changes one selected identity, replaces a history digest and reverses the expected target order in three separate in-memory tests. Success requires rejection for the intended reason each time.

## What is checked

1. Verify the trial manifest digest, Python version and listed source fingerprints. Partition the original draw into per-world jobs. Each worker gives the original runner one case and restores its auxiliary random stream immediately before that world's draws. The worker restores the global board number when comparing results.
2. Reconstruct the opening from the native world, recompute capacities and disable minima. Compare every leg's initial state, including board, event queue, server settings, actor views and priorities. For each of the 17 selected actors, concatenate their original within-course lists in the prescribed order. Check the 17 untreated actors against the native world. During play, check every selected actor's add against the first available, compatible section in the expected list.
3. Enumerate compatible schedules for two disjoint groups of courses, then join on disjoint slot sets. Recompute quality from daily calendars. Equal binary64 scores use section appearance order in the E course sequence. Compare the entire ordered plan held by the original static policy on every decision. Rank legal additions by target position, then use the common E-course fallback and best resulting quality. Check all operations, including waits, logins, syncs and finishes.
4. Compare each focal observation/action stream with its archived digest. Check the opening digest, decision count, leg identifiers, completion, coverage, earned quality and invalid actions. Histories are compared through digests because the trial archive contains no individual messages.

## Reading the results

Across 96 openings there were 131,272 feasible schedules. In 45 worlds multiple schedules shared the highest computed quality. All 20,361 focal decisions matched, including 498 fallback add attempts. The selected background players made 126,395 checked add attempts. Attempts include retries and may fail at the server. Counts describe repeated decisions within the same worlds.

The verification shares the upstream case draw, world generator, event engine, Planner and terminal scorer. The checker supplies its own opening optimizer and action expectations. It checks the intervention at initialization and checks selected actors' add choices when issued. It does not independently decide when they should release, log in or issue an add. It does not audit the other entrants, reproduce confidence intervals, or provide evidence on fresh worlds.
