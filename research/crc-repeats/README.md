# Repeated tests of the 56 three-course subsets

This extension measures how much the original 56-subset result varies with new worlds. The set of courses and the six Core profiles are fixed. The original panel used one world per profile and subset. Each of three new panels adds one fresh world to every such stratum. All summaries weight the 336 strata equally.

## Replay

Use Linux with CPython 3.12.16 and the pinned CRC Arena checkout described in the supplement. Run the following from the checkout. The default layout places `crc-transfer` and `crc-pilot` next to `crc-repeats`. If needed, add `--root PATH` pointing to the directory containing those two dependencies.

```sh
python3 ../crc-repeats/replicate.py --verify --jobs 5
```

This command reruns the 1,008 new worlds, checks the original `partitions.csv` against `partitions.json`, validates the design and checks both new files byte for byte. To rerun the original 336 worlds as well, use `python3 ../crc-transfer/partitions.py --verify --jobs 5`. Assertions must be enabled. Without `--verify`, the script creates both output files only when neither exists. Only the standard library and the supplied Python source are required.

## Design

The original board indices run from 0 to 335. Fresh panels use 336–671, 672–1007 and 1008–1343. The generator seed 1901843 and three repeats were fixed before inspecting their outcomes. This is a follow-up to an observed pattern, with no external preregistration. In panel, Core profile and lexicographic subset-index order, one `Random(1901843)` stream draws seeds as `(1 << 210) + rng.getrandbits(206)`. The checks require distinct world seeds across all four panels.

Each new world calls `partitions.one` unchanged. New board indices give fresh actor selections, within-block permutations and capacity draws. Within a world the same 17 of 34 background actors use the same within-block permutations in both crowd conditions. E puts the three-course subset first and L puts the complementary five courses first. AI always comes last. The focal static policy uses its own fixed within-block order and the same opening optimum under both orders. The planner is its rival. Supply is 0.88 and minima are disabled. The event histories can diverge after play begins.

## Reading the files

`replicate.csv` contains 8,064 new focal legs, eight per world. Each row gives panel, board, profile, seed, subset, crowd, focal method, seat, completion, weighted coverage, earned score and the number of feasible opening plans. Original legs remain in `../crc-transfer/partitions.csv`. Read seeds as decimal integers or strings to retain all digits.

In `replicate.json`, each two-letter cell gives crowd first and focal order second. The effect vectors are ordered as follows.

1. Under crowd E, the difference in completion between methods E and L is D_E = EE − EL.
2. Under crowd L, the corresponding difference is D_L = LE − LL.
3. The interaction is I = D_E − D_L.

`effects_pp` reports percentage points. For each subset, `subset_effect_counts` gives the three integer numerators. Divide by `per_subset_cell` and multiply by 100 for percentage points. Positive, zero and negative count subsets by the sign of I. Strict means D_E > 0 and D_L < 0 for that subset. A positive I can occur when both differences favor the same order. `subset_stability` compares original classifications with pooled fresh classifications, and separately counts subsets meeting each condition in every panel.

For an individual comparison, hold both world and focal seat fixed and inspect all four outcomes. The 3 × 3 `paired_seat_table` indexes D_E by row and D_L by column in the order −1, 0, +1. The lower left cell counts strict individual reversals and the upper right counts opposite reversals. These counts and the subset signs answer different questions. Seats share a world.

## Results

The pooled interaction was 38.94 percentage points on fresh worlds. A strict reversal occurred for 54 of the 56 subsets after pooling, and for 21 subsets on every fresh panel considered separately. Only 163 of the 2,016 individual world–seat comparisons (8.09%) had the strict reversal. Two comparisons reversed in the opposite direction.

| Panel | Legs per subset per cell | D_E (pp) | D_L (pp) | I (pp) | Positive subsets | Strict subsets | Strict world–seat comparisons |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Original | 12 | +18.30 | −19.20 | 37.50 | 51 | 35 | 54 / 672 |
| Fresh 1 | 12 | +20.83 | −19.94 | 40.77 | 55 | 39 | 58 / 672 |
| Fresh 2 | 12 | +20.09 | −20.98 | 41.07 | 55 | 42 | 55 / 672 |
| Fresh 3 | 12 | +18.30 | −16.67 | 34.97 | 55 | 35 | 50 / 672 |
| Fresh pooled | 36 | +19.74 | −19.20 | 38.94 | 56 | 54 | 163 / 2,016 |
| All four pooled | 48 | +19.38 | −19.20 | 38.58 | 56 | 54 | 217 / 2,688 |

Of 35 originally strict subsets, 24, 26 and 21 were strict in fresh panels 1, 2 and 3 respectively. The fresh pool classified 34 of those 35 as strict, along with 20 of the other 21. Only 13 were strict in all four panels. Pooling triples the fresh sample per subset relative to the original, so the pooled count alone can obscure changes in individual signs.

The fresh pool has two exceptions. For BIO MAT POL the two signed differences have numerators 0 and −2 out of 36. For DATA POL HCM they are +8 and +1. In the four-panel pool BIO MAT POL becomes strict and BIO MAT ORG becomes tied under crowd E. The count of 54 stays the same even as one subset changes places with another.

## Uncertainty

| Fresh contrast | Estimate (pp) | Standard error (pp) | Normal 95% interval (pp) | Bootstrap 95% interval (pp) |
| --- | ---: | ---: | ---: | ---: |
| D_E | +19.74 | 1.24 | [17.32, 22.17] | [17.81, 21.78] |
| D_L | −19.20 | 1.12 | [−21.39, −17.01] | [−20.98, −17.46] |
| I | +38.94 | 1.61 | [35.78, 42.10] | [36.41, 41.57] |

Both interval calculations target the three pooled fresh contrasts. They keep all eight outcomes of a world together and treat the 336 strata as fixed. The bootstrap uses 4,000 draws from `Random(731)`, resampling three worlds with replacement in each stratum in first-appearance order. It reports the sorted values at zero-based indices 100 and 3899, following the pilot convention.

With only three worlds per stratum, the empirical bootstrap variance is two thirds of the estimate based on the usual sample variance. The supplementary normal approximation addresses this sensitivity. For each contrast, let s²_h be the sample variance of the three seat-averaged world differences in stratum h, expressed as proportions and using divisor two. The standard error in percentage points is 100 × sqrt(Σ_h s²_h / 3) / 336. The interval is the estimate plus or minus 1.96 standard errors. This calculation assumes independent draws across worlds. Neither approach gives simultaneous coverage or intervals for individual subsets. Both are descriptive and conditional on the generator and fixed design.

Code and notes are released under the MIT license in the supplement root.
