"""Verify a CRC Arena run and report paired results by track."""
import argparse
import csv
import json
import math
import random
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

from . import __version__
from .contest import POLICIES, frozen, hash_obj, points
from .scoring import evaluate
from .worlds import CORE, DEADLINE, DIAGNOSTIC, REGIMES, TRANSFER, make_world

TRACKS = {"core": CORE, "transfer": TRANSFER, "diagnostic": DIAGNOSTIC}
SCORES = ("complete", "coverage", "quality", "earned")
COUNTERS = ("actions", "requests", "timeouts", "full", "invalid", "lost_cancel", "think_ms")
USAGE = ("calls", "metered_calls", "prompt_tokens", "completion_tokens")
COLUMNS = {"board", "group", "repeat", "seatA", "pointA"} | {
    f"{s}_{k}" for s in "AB" for k in (*SCORES, *COUNTERS, *USAGE, "fault", "held")
}
MIN_WORLDS, RESAMPLES, SEED = 10, 4000, 731


def _unique(pairs):
    obj = dict(pairs)
    if len(pairs) != len(obj):
        raise ValueError("duplicate JSON key")
    return obj


def _finite(value):
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("non-finite number")
    return number


def _count(value):
    if not (value.isascii() and value.isdecimal()):
        raise ValueError("expected a nonnegative integer")
    return int(value)


def _manifest(path):
    meta = json.loads((path / "reveal.json").read_text(encoding="utf8"),
                      object_pairs_hook=_unique, parse_float=_finite, parse_constant=_finite)
    if hash_obj(meta) != (path / "commitment.txt").read_text(encoding="utf8").strip():
        raise ValueError("commitment mismatch")
    if not isinstance(meta, dict) or meta.get("files") != frozen():
        raise ValueError("code fingerprint mismatch")
    required = {"version", "names", "entrants", "cases", "repeats", "step_ms",
                "python", "practice", "audit"}
    if not required <= meta.keys():
        raise ValueError("incomplete manifest")
    if meta["version"] != __version__ or any(type(meta[k]) is not bool for k in ("audit", "practice")):
        raise ValueError("invalid benchmark version or flags")
    step, repeats = meta["step_ms"], meta["repeats"]
    if (type(repeats) is not int or repeats < 1 or
            (step is not None and (type(step) is not int or step < 1))):
        raise ValueError("invalid clock or repeat count")
    for field in ("entrants", "names"):
        values = meta[field]
        if not (isinstance(values, list) and len(values) == 2 and
                all(isinstance(v, str) and v.strip() and v.isprintable() for v in values)):
            raise ValueError("invalid entrant metadata")
    for spec, name in zip(meta["entrants"], meta["names"]):
        if spec != "model" and (spec not in POLICIES or name != spec):
            raise ValueError("unknown or mislabeled entrant")

    cases = meta["cases"]
    if not isinstance(cases, list) or not cases:
        raise ValueError("empty or invalid case list")
    for c in cases:
        if not (isinstance(c, list) and len(c) == 2 and isinstance(c[0], str)
                and c[0] in REGIMES and type(c[1]) is int):
            raise ValueError("invalid case or regime")
    if len(set(map(tuple, cases))) != len(cases):
        raise ValueError("duplicate world")
    counts = Counter(group for group, _ in cases)
    for groups in TRACKS.values():
        if len({counts[g] for g in groups if g in counts}) > 1:
            raise ValueError("unbalanced groups within a track")
    return meta


def _usage(row, side, spec, actions):
    fault = row[side + "_fault"]
    fields = [row[f"{side}_{k}"] for k in USAGE]
    if spec != "model":
        if fault or any(fields):
            raise ValueError("unexpected model telemetry for baseline")
        return
    if fault not in ("", "connector"):
        raise ValueError("unknown connector fault")
    if fault and not any(fields):
        return  # The process may have failed before emitting telemetry.
    calls, metered, prompt, completion = map(_count, fields)
    if (calls > actions or (not fault and calls != actions) or metered > calls
            or (not metered and (prompt or completion))):
        raise ValueError("inconsistent model telemetry")


def _check_player(row, side, spec, step, world):
    _, _, courses, sections, pref, *_ = world
    ids = row[side + "_held"].split()
    if " ".join(sorted(ids)) != row[side + "_held"] or not set(ids) <= sections.keys():
        raise ValueError("invalid terminal section list")
    taken = {sections[s]["course"] for s in ids}
    slots = [t for s in ids for t in sections[s]["slots"]]
    if len(taken) != len(ids) or len(set(slots)) != len(slots):
        raise ValueError("duplicate course or timetable clash")
    scores = {k: _finite(row[f"{side}_{k}"]) for k in SCORES}
    if scores != evaluate(ids, sections, courses, pref):
        raise ValueError("terminal score mismatch")

    counts = {k: _count(row[f"{side}_{k}"]) for k in COUNTERS}
    actions, requests = counts["actions"], counts["requests"]
    at_risk = {s["course"] for s in sections.values() if s["min_size"] > 0}
    if (not 1 <= actions <= DEADLINE or counts["think_ms"] < actions
            or (step is not None and (counts["think_ms"] != step * actions
                                      or step * (actions - 1) >= DEADLINE))
            or requests + counts["invalid"] > actions
            or counts["timeouts"] > requests
            or counts["lost_cancel"] > len(at_risk - taken)
            or len(ids) + counts["lost_cancel"] + counts["full"] > requests):
        raise ValueError("inconsistent decision, clock or request counters")
    _usage(row, side, spec, actions)
    return scores


def load(folder):
    """Check the current version, full paired design and terminal scores.

    A local commitment alone cannot authenticate the organizer or prove that
    every action was executed. Preserve the external pledge and audit traces.
    """
    path = Path(folder)
    meta = _manifest(path)
    with (path / "duels.csv").open(encoding="utf8", newline="") as f:
        try:
            reader = csv.DictReader(f, strict=True)
            if (not reader.fieldnames or set(reader.fieldnames) != COLUMNS
                    or len(reader.fieldnames) != len(COLUMNS)):
                raise ValueError("invalid or duplicate duel columns")
            rows = list(reader)
        except csv.Error as exc:
            raise ValueError("invalid duel CSV") from exc
    cases, repeats = meta["cases"], meta["repeats"]
    if len(rows) != 2 * len(cases) * repeats:
        raise ValueError("missing or extra legs")
    seen = set()
    by_board = defaultdict(list)
    for row in rows:
        if None in row or None in row.values():
            raise ValueError("missing or extra CSV cells")
        key = tuple(_count(row[k]) for k in ("board", "repeat", "seatA"))
        i, rep, seat = key
        if (key in seen or i >= len(cases) or rep >= repeats or seat > 1
                or row["group"] != cases[i][0]):
            raise ValueError("duplicate, unmatched or wrong group")
        seen.add(key)
        by_board[i].append(row)
    for i, legs in by_board.items():
        world = make_world(*cases[i])
        for row in legs:
            a, b = (_check_player(row, s, spec, meta["step_ms"], world)
                    for s, spec in zip("AB", meta["entrants"]))
            if points(a, b) != _finite(row["pointA"]):
                raise ValueError("invalid duel result")
    return meta, rows


def _bootstrap(strata):
    """Each item is one world's (A points, A minus B completion) pair."""
    if min(map(len, strata)) < MIN_WORLDS:
        return None, None
    rng = random.Random(SEED)
    samples = ([], [])
    for _ in range(RESAMPLES):
        scores = [0.0, 0.0]
        for worlds in strata:
            selected = rng.choices(worlds, k=len(worlds))
            for j, values in enumerate(zip(*selected)):
                scores[j] += sum(values) / len(values)
        for sample, score in zip(samples, scores):
            sample.append(score / len(strata))
    for sample in samples:
        sample.sort()
    tail = RESAMPLES // 40
    return tuple([sample[tail], sample[-tail - 1]] for sample in samples)


def _player(legs, games, side, spec):
    def total(key):
        return sum(int(r[f"{side}_{key}"] or 0) for r in legs)

    def average(key):
        return mean(float(r[f"{side}_{key}"]) for r in legs)

    full = [r for r in legs if float(r[side + "_complete"])]
    reliable = sum(all(float(r[side + "_complete"]) for r in rs) for rs in games.values())
    faults = sum(bool(r[side + "_fault"]) for r in legs)
    metrics = {key: total(key) for key in COUNTERS}
    metrics.update(
        complete=len(full) / len(legs),
        coverage=average("coverage"),
        earned=average("earned"),
        quality_if_complete=mean(float(r[side + "_quality"]) for r in full) if full else None,
        reliability=reliable / len(games),
        invalid_rate=total("invalid") / total("actions"),
        timeout_rate=total("timeouts") / total("requests") if total("requests") else None,
        faults=faults,
        fault_rate=faults / len(legs),
        think_ms_per_leg=average("think_ms"),
    )
    # Calls are confirmed by the connector. Missing usage is never imputed.
    if spec == "model":
        metrics.update({key: total(key) for key in USAGE})
    return metrics


def _track(meta, legs, groups, fault_free):
    games = defaultdict(list)
    for row in legs:
        games[int(row["board"])].append(row)
    metrics = dict(
        worlds=len(games), legs=len(legs),
        **{s: _player(legs, games, s, spec) for s, spec in zip("AB", meta["entrants"])},
    )
    if not fault_free:
        # Keep all legs for diagnostics. A single connector failure invalidates
        # all comparisons, including tracks without a local failure.
        return dict(**metrics, groups={}, wins=None, draws=None, losses=None,
                    point_rate_A=None, completion_delta=None,
                    point_rate_A_ci95=None, completion_delta_ci95=None)
    cells = defaultdict(list)
    for board, rs in sorted(games.items()):
        point = mean(float(r["pointA"]) for r in rs)
        delta = mean(float(r["A_complete"]) - float(r["B_complete"]) for r in rs)
        cells[meta["cases"][board][0]].append((point, delta))
    by_group = {
        g: dict(worlds=len(cells[g]), point_rate_A=mean(x for x, _ in cells[g]),
                completion_delta=mean(d for _, d in cells[g]))
        for g in groups if g in cells
    }
    point_ci, delta_ci = _bootstrap([cells[g] for g in by_group])
    wdl = Counter(float(r["pointA"]) for r in legs)
    return dict(
        **metrics, groups=by_group,
        wins=wdl[1], draws=wdl[.5], losses=wdl[0],
        point_rate_A=mean(g["point_rate_A"] for g in by_group.values()),
        completion_delta=mean(g["completion_delta"] for g in by_group.values()),
        point_rate_A_ci95=point_ci, completion_delta_ci95=delta_ci,
    )


def analyze(folder):
    """Return a JSON-compatible summary without private seeds or observations."""
    meta, rows = load(folder)
    fault_free = not any(r[s + "_fault"] for s in "AB" for r in rows)
    tracks = {}
    for label, groups in TRACKS.items():
        legs = [r for r in rows if r["group"] in groups]
        if legs:
            tracks[label] = _track(meta, legs, groups, fault_free)
    return dict(
        version=meta["version"], names=meta["names"], step_ms=meta["step_ms"],
        commitment=hash_obj(meta), repeats=meta["repeats"],
        practice=meta["practice"], audit=meta["audit"], fault_free=fault_free,
        bootstrap=dict(unit="world", strata="group", seed=SEED, resamples=RESAMPLES,
                       min_worlds_per_group=MIN_WORLDS, confidence=.95, method="percentile"),
        tracks=tracks,
    )


def _pct(x):
    return "n/a" if x is None else f"{x:.2%}"


def _interval(bounds):
    return "" if bounds is None else f" [{bounds[0]:.2%}, {bounds[1]:.2%}]"


def render(summary):
    """Readable view of the exact values returned by analyze()."""
    clock = "measured" if summary["step_ms"] is None else f"{summary['step_ms']} ms fixed"
    a, b = summary["names"]
    lines = [f"A = {a}    B = {b}    clock = {clock}    repeats = {summary['repeats']}"]
    if summary["practice"]:
        lines.append("Practice run with a public seed.")
    if not summary["fault_free"]:
        lines.append("INVALID FOR RANKING. Connector faults detected. All legs retained.")
    for label, t in summary["tracks"].items():
        lines.append(f"{label.title()}  worlds={t['worlds']} legs={t['legs']}")
        if summary["fault_free"] and len(t["groups"]) < len(TRACKS[label]):
            lines.append("  Subset only. Missing groups " + ", ".join(
                g for g in TRACKS[label] if g not in t["groups"]))
        if summary["fault_free"]:
            lines.append(
                f"  A W/D/L={t['wins']}/{t['draws']}/{t['losses']}  "
                f"A points={t['point_rate_A']:.2%}{_interval(t['point_rate_A_ci95'])}  "
                f"completion A-B={t['completion_delta']:+.2%}{_interval(t['completion_delta_ci95'])}"
            )
            if t["point_rate_A_ci95"] is None:
                lines.append(f"  Demo only. No interval below {MIN_WORLDS} worlds per group.")
            else:
                lines.append(f"  Brackets give paired stratified bootstrap 95% intervals "
                             f"({RESAMPLES} draws, seed {SEED}).")
            lines.append("  A points by group  " + "  ".join(
                f"{group}={g['point_rate_A']:.1%}" for group, g in t["groups"].items()))
        for side in "AB":
            p = t[side]
            lines.append(
                f"  {side}  complete={p['complete']:.2%} coverage={p['coverage']:.2%} "
                f"earned={p['earned']:.2%} Q|complete={_pct(p['quality_if_complete'])} "
                f"reliability={p['reliability']:.2%}"
            )
            lines.append(
                f"     invalid/decision={p['invalid_rate']:.2%} "
                f"timeouts/request={_pct(p['timeout_rate'])} "
                f"faults={p['faults']} ({p['fault_rate']:.2%}) "
                f"charged_ms/leg={p['think_ms_per_leg']:.1f}"
            )
            if "calls" in p:
                lines.append("     Known usage  " + "  ".join(f"{k}={p[k]}" for k in USAGE))
    lines.extend([
        "Reliability is the share of worlds completed in both seats on every repeat.",
        "Each group has equal weight. Each sampled world keeps all legs together.",
        "Intervals describe sampled worlds for this matchup. Small or constant samples "
        "can understate uncertainty. No significance test.",
    ])
    return "\n".join(lines)


def report(folder):
    return render(analyze(folder))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--json", action="store_true", help="print machine-readable results")
    args = parser.parse_args(argv)
    try:
        summary = analyze(args.folder)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(summary, allow_nan=False, indent=2) if args.json else render(summary))
    if not summary["fault_free"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
