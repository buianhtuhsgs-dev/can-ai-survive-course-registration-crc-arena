# SPDX-License-Identifier: MIT
"""Repeat the 56 fixed CRC transfer comparisons on three fresh panels."""
import argparse
import csv
import io
import json
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from math import sqrt
from pathlib import Path
from random import Random
from statistics import NormalDist, median, variance

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PANEL_SEED, BOOT_SEED, B = 1901843, 731, 4000
REPEATS = 3
CELLS = ("EE", "EL", "LE", "LL")


def jobs(pt):
    strata = list(product(pt.CORE, pt.BLOCKS))
    size = len(strata)
    assert size == 336 and len(pt.BLOCKS) == 56
    rng = Random(PANEL_SEED)
    tasks = [(i, g, (1 << 210) + rng.getrandbits(206), block)
             for i, (g, block) in enumerate(strata * REPEATS, start=size)]
    assert len(set(s for i, g, s, block in tasks)) == REPEATS * size
    return tasks


def simulate(pt, tasks, workers):
    rows = []
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for n, batch in enumerate(pool.map(pt.one, tasks, chunksize=1), 1):
            for row in batch:
                rows.append(dict(panel=1 + (n - 1) // 336, **row))
            if n % 112 == 0:
                print(n, "of", len(tasks), "new worlds", flush=True)
    return rows


def to_csv(rows):
    out = io.StringIO()
    w = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return out.getvalue()


def load_pt(root):
    sys.path.insert(0, str(root / "crc-transfer"))
    import partitions as pt
    return pt


def validated_worlds(pt, rows, tasks):
    """Check the design and assemble four paired completion outcomes per seat."""
    rng = Random(15001727)
    baseline = [(i, g, (1 << 154) + rng.getrandbits(150), block)
                for i, (g, block) in enumerate(product(pt.CORE, pt.BLOCKS))]
    plan = baseline + tasks
    assert len({s for _, _, s, _ in plan}) == len(plan) == 1344
    assert len(rows) == 8 * len(plan)
    worlds = {}
    for i, g, seed, block in plan:
        label = " ".join(pt.ORDER[k] for k in block)
        assert 0 <= i < len(plan) and i not in worlds
        legs = rows[8*i:8*i+8]
        assert len({int(r["opening_plans"]) for r in legs}) == 1
        outcomes = {}
        for r in legs:
            assert (int(r["panel"]), int(r["board"]), r["profile"], int(r["seed"]), r["block"]) == (
                i // 336, i, g, seed, label)
            key = (r["crowd"] + r["method"], int(r["seat"]))
            assert key not in outcomes and int(r["complete"]) in (0, 1)
            outcomes[key] = int(r["complete"])
        seats = [tuple(outcomes[c, j] for c in CELLS) for j in (0, 1)]
        worlds[i] = (g, label, seats)
    return list(worlds.values())


def effects(vals):
    """Signed early-minus-late differences under E and L, then their difference."""
    ee, el, le, ll = vals
    return ee - el, le - ll, (ee - el) - (le - ll)


def summarize(worlds):
    by_block = defaultdict(list)
    pairs = Counter()
    seats = []
    for _, block, both in worlds:
        for vals in both:
            seats.append(vals)
            by_block[block].append(vals)
            e, l, _ = effects(vals)
            pairs[e, l] += 1
    assert len(by_block) == 56 and len(set(map(len, by_block.values()))) == 1
    sub_n = len(seats) // 56
    totals = tuple(map(sum, zip(*seats)))
    counts = {k: effects(map(sum, zip(*v))) for k, v in by_block.items()}
    interactions = [x[2] for x in counts.values()]
    return dict(
        worlds=len(worlds), legs=4*len(seats), per_cell=len(seats),
        per_subset_cell=sub_n, successes=dict(zip(CELLS, totals)),
        effects_pp=[round(100*v/len(seats), 5) for v in effects(totals)],
        positive=sum(i > 0 for i in interactions), zero=interactions.count(0),
        negative=sum(i < 0 for i in interactions),
        strict=sum(e > 0 and l < 0 for e, l, _ in counts.values()),
        opposite_strict=sum(e < 0 and l > 0 for e, l, _ in counts.values()),
        median_interaction_pp=round(100*median(interactions)/sub_n, 5),
        paired_seat_table=[[pairs[e, l] for l in (-1, 0, 1)] for e in (-1, 0, 1)],
        strict_paired_seats=pairs[1, -1], opposite_strict_paired_seats=pairs[-1, 1],
        subset_effect_counts=counts)


def stability(panels, fresh):
    def compare(test):
        def hits(summary):
            return {k for k, v in summary["subset_effect_counts"].items() if test(*v)}
        original, *new = map(hits, panels)
        pooled = hits(fresh)
        return dict(original_and_fresh=len(original & pooled),
                    original_only=len(original - pooled),
                    fresh_only=len(pooled - original),
                    neither=56 - len(original | pooled),
                    all_three_fresh_panels=len(set.intersection(*new)),
                    all_four_panels=len(original.intersection(*new)))
    return dict(positive=compare(lambda e, l, i: i > 0),
                strict=compare(lambda e, l, i: e > 0 and l < 0))


def uncertainty(worlds):
    """Draw three complete worlds with replacement in each fixed stratum."""
    strata = defaultdict(list)
    for g, label, seats in worlds:
        strata[g, label].append(effects(map(sum, zip(*seats))))
    assert len(strata) == 336 and all(len(v) == 3 for v in strata.values())
    rng = Random(BOOT_SEED)
    samples = [[], [], []]
    n = 2 * len(worlds)
    for _ in range(B):
        draw = [v for group in strata.values() for v in rng.choices(group, k=3)]
        for dest, col in zip(samples, zip(*draw)):
            dest.append(sum(col))
    intervals = []
    for dist in samples:
        dist.sort()
        intervals.append([round(100 * dist[j] / n, 5) for j in (100, 3899)])
    boot = dict(resamples=B, seed=BOOT_SEED, strata=len(strata), worlds_per_stratum=3,
                percentile_indices=[100, 3899], intervals_pp=intervals)
    # Sensitivity check using unbiased within-stratum variance estimates.
    # Each world vector contains sums over both seats, hence the factor 50.
    se, bounds = [], []
    z = NormalDist().inv_cdf(0.975)
    for j in range(3):
        groups = [[v[j] for v in group] for group in strata.values()]
        estimate = 100 * sum(map(sum, groups)) / n
        err = 50 * sqrt(sum(variance(x) / len(x) for x in groups)) / len(groups)
        se.append(round(err, 5))
        bounds.append([round(estimate + sign*z*err, 5) for sign in (-1, 1)])
    return boot, dict(standard_errors_pp=se, intervals_pp=bounds)


def analyze(pt, rows, tasks):
    source = Path(pt.__file__).resolve().parent
    with (source / "partitions.csv").open(encoding="utf-8", newline="") as f:
        old = [dict(panel=0, **row) for row in csv.DictReader(f)]
    expected = json.loads((source / "partitions.json").read_text(encoding="utf-8"))
    assert json.loads(json.dumps(pt.totals(old))) == expected
    worlds = validated_worlds(pt, old + rows, tasks)
    panels = [summarize(worlds[i:i+336]) for i in range(0, len(worlds), 336)]
    fresh = summarize(worlds[336:])
    for data, subset in zip(panels, [old] + [rows[i:i+2688] for i in range(0, len(rows), 2688)]):
        reference = pt.totals(subset)
        assert reference["successes"] == data["successes"]
        assert reference["order_differences_and_interaction_pp"] == data["effects_pp"]
        assert reference["difference_counts_by_block_out_of_12"] == data["subset_effect_counts"]
        assert reference["strict_reversals"] == data["strict"]
    boot, normal = uncertainty(worlds[336:])
    return dict(
        design=dict(seed=PANEL_SEED, seed_offset=str(1 << 210), random_bits=206,
                    fresh_panels=REPEATS, profiles=list(pt.CORE), subsets=56,
                    effects=["EE-EL", "LE-LL", "(EE-EL)-(LE-LL)"],
                    paired_seat_table_rows_E_and_columns_L=[-1, 0, 1]),
        original=panels[0], fresh_panels=panels[1:], fresh_pooled=fresh,
        combined=summarize(worlds), subset_stability=stability(panels, fresh),
        fresh_paired_bootstrap_95=boot, fresh_stratified_normal_95=normal)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="replay and compare both output files")
    parser.add_argument("--jobs", type=int, default=5)
    parser.add_argument("--root", type=Path, default=HERE.parent,
                        help="parent of crc-transfer and crc-pilot (default: parent of this directory)")
    args = parser.parse_args()
    if not __debug__ or args.jobs < 1:
        parser.error("enable assertions and use a positive worker count")
    csv_path = HERE / "replicate.csv"
    json_path = HERE / "replicate.json"
    if not args.verify and (csv_path.exists() or json_path.exists()):
        parser.error("outputs already exist, use --verify to compare without overwriting")
    pt = load_pt(args.root.resolve())
    tasks = jobs(pt)
    rows = simulate(pt, tasks, args.jobs)
    report = analyze(pt, rows, tasks)
    files = [(csv_path, to_csv(rows)), (json_path, json.dumps(report, indent=2) + "\n")]
    for path, payload in files:
        if args.verify:
            assert path.read_bytes() == payload.encode("utf-8"), path.name
        else:
            with path.open("x", encoding="utf-8", newline="") as f:
                f.write(payload)
    print("Verified" if args.verify else "Created", "replicate.csv and replicate.json")
    print("Fresh effects (pp)", report["fresh_pooled"]["effects_pp"])
    print("Paired intervals (pp)", report["fresh_paired_bootstrap_95"]["intervals_pp"])


if __name__ == "__main__":
    main()
