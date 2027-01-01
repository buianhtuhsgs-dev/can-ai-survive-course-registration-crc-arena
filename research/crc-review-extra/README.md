# Opponent sensitivity on the revealed matched trial

This is a post hoc check using the same 96 worlds as the five-policy matched trial. It contributes 1,920 added legs and zero additional independent worlds. Use the original trial records and unchanged code. Place `crc-review-extra`, `crc-pilot` and the pinned `crc-arena` source tree beside one another.

The direct rival changes from Planner, a width-16 beam search policy with limited repair, to Support, a reference policy that enumerates compatible complete plans and prioritizes sections appearing in many surviving plans for constrained courses. This tests whether the measured population interaction depends on the single choice of the other scored entrant. The 17 treated background actors, 17 remaining actors, matched opening boards, capacity draws, clock and focal entrants remain paired. Later traffic and decisions can change.

## Verification

Use CPython 3.12.16, with assertions enabled and no additional packages. These commands rerun the alternate-opponent panel, compare all per-leg outputs and histories to the included results, then check the per-profile descriptive table.

```sh
cd crc-arena
python3 -B ../crc-review-extra/alternate.py verify --jobs 5
python3 -B ../crc-review-extra/profiles.py verify
```

For a quick recalculation from stored results without running the simulator, replace `verify` in the first command with `summarize`. To generate the data in a new output directory, copy both scripts to another sibling directory, then run them with `generate` in the same order. They refuse to overwrite results.

The first script verifies the original trial code manifest and reference summary. It temporarily substitutes the direct opponent factory within each simulation worker. No focal entrant asks for Planner. The script checks one replacement per leg and matches each opening digest to the original trial by board, profile, focal policy, crowd and orientation. The two result files contain the alternate per-leg records and paired statistics.

## Estimands

For a fixed direct rival, the interaction is the Early minus Late completion advantage under crowd E, less the Early minus Late advantage under crowd L. All four legs per world and all focal policies remain together. We report the interaction for Support and its paired difference from the interaction for Planner. Bootstrap intervals use 4,000 paired draws of worlds within each of six strata, seed 731. They are descriptive, with no multiplicity adjustment. The sign-change counts in the summary use the focal policy's completion when facing each rival.

In `profiles.csv`, gap columns are counts of completions for Early minus Late and the interaction is in percentage points. For a positive or negative crossover, the equalizing E weight is the solution to w · gap_E + (1−w) · gap_L = 0. It is an empirical sensitivity diagnostic for the fixed pair of policies. It is not an estimate of the frequency of actual student behaviors. Each profile has only 16 independent worlds.

An interval spanning zero for an interaction difference does not establish equivalence. The check covers two reference rivals, in one fixed simulator distribution. It cannot validate arbitrary opponents, field realism or LLM behavior.

For paired intervals on the two aggregate Early minus Late differences, run `python3 -B ../crc-review-extra/pooled.py` from the CRC source checkout. Compare the output with `pooled.json`. These differences average both crowds before comparing policies. They address a different question from the difference in crowd-specific advantages.

## Results in brief

Against Support, Early completed 111 and Late 69 of the 192 legs under crowd E. Under crowd L the counts were 79 and 125. The interaction was 45.83 percentage points [35.94, 55.21]. Compared with the original 47.40 against Planner, the paired change was −1.56 points [−7.29, 4.69]. Four of six individual profiles had strict sign reversals for both rivals. Both orders always completed under the calm profile. In rush, neither order exceeded seven of 32 completions in any crowd–rival combination.

Equal-weight completion differences for Early minus Late were +0.26 points [−4.95, 5.21] against Planner and −1.04 points [−6.51, 4.43] against Support. Both aggregate intervals include zero. This does not imply identical performance in the two populations.
