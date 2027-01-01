# Personal priorities and alignment

All six arms share the same 192 new opening boards, capacities, direct rival, network model and focal target. The main matched trial used a different set of 96 worlds. Each cell contains 384 legs per policy, grouped as two positions per world. The four-arm design is recorded in [DESIGN.md](DESIGN.md). A further P–Q control was designed after seeing the A–B results. It reuses these 192 worlds. No new enrollment records or language model calls are needed.

| Arm | Selected 17 actors | Other 17 | Early | Late |
| --- | --- | --- | ---: | ---: |
| C | Original E order | Native | 223 | 149 |
| D | Original L order | Native | 154 | 250 |
| A | Individual section utility | Personal mix | 195 | 213 |
| B | Individual compatibility plan | Same personal mix | 173 | 195 |
| P | Same taste as A, first block promoted | Same personal mix | 188 | 158 |
| Q | Same taste as A, first block deferred | Same personal mix | 194 | 232 |

In C and D all students require all courses. In the other four arms every background actor draws a personal list as described in [cohort.md](cohort.md). Each unselected actor follows either A or B by a fixed fair draw. P and Q keep each selected actor's requirements, their personal ordering within each block and the AI section in its original position if requested. Only the order across the two non-AI blocks changes between P and Q. An actor finishes when online with all requested subjects. Selection of 17 actors, preferences and draws are identical across the appropriate paired arms. Each of the 192 new boards is used 24 times.

The difference of Early-minus-Late gaps in percentage points is 44.27 for C–D, 1.04 for A–B and 17.71 for P–Q. Only the first and third pairs have gaps of opposite signs. Comparing C–D and A–B changes the demand model in several ways. P–Q tests whether shared block alignment can also induce a reversal under heterogeneous requirements. Neither the prevalence of such alignment nor real student behavior is estimated here.

## Reproduce

Run from the engine checkout. For a copy of this directory inside the Git repository use the paths below. When using a standalone supplement replace `research` with its path.

```sh
python3 -B research/crc-personal/personal.py --verify --jobs 4
python3 -B research/crc-personal/alignment.py --verify --jobs 4
```

Without `--verify` the tools create new files and refuse to overwrite them. The second tool needs the first CSV. They use the standard library and the unchanged pilot sampling helpers. Use CPython 3.12.16, keep assertions enabled and preserve LF line endings.

In both CSVs, `board` identifies a world, `group` its profile, `seat` the focal position, and `complete` the binary focal outcome. The seed is a long integer, best read as a string. Requirement counts and changed-list counts in the first CSV describe the personal construction once per world. These columns repeat on each row including the matched reference for convenience. Do not sum them across legs. The strict pair count compares all four outcomes for each world and position. Positive denotes a strict win for Early in the first arm and Late in the second. An omitted direction has count zero. The bootstrap uses the whole world as the resampling unit within profile.
