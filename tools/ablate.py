"""Measure how often entrant B changes entrant A's final schedule.

Run from the repository root with
    python -m tools.ablate RUN_DIRECTORY [--jobs 4]

Use a completed fixed-clock contest between two built-in policies. Each leg
is first checked by rerunning the original policies. A second world with the
same seed, seats and clock replaces B with an immediate finish. Both runs
start with fresh policies. This measures the total effect of B's participation,
including queue delays and changes in the background students' behavior.
The counts describe paired legs. Mirrored seats and repeats share a board.
"""
import argparse
import json
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor

from crc_arena.contest import POLICIES, hash_obj
from crc_arena.engine import Arena
from crc_arena.new_agents import new_agent
from crc_arena.report import load


def _finish(obs):
    return {"op": "finish"}


def _changes(before, after):
    coverage = before["coverage"] != after["coverage"]
    earned = before["earned"] != after["earned"]
    original, solo = before["complete"], after["complete"]
    return dict(
        legs=1,
        held_changed=int(set(before["held"].split()) != set(after["held"].split())),
        coverage_changed=int(coverage),
        earned_changed=int(earned),
        score_changed=int(coverage or earned),
        complete_with_b=original,
        complete_without_b=solo,
        completion_changed=int(original != solo),
        incomplete_to_complete=int(original < solo),
        complete_to_incomplete=int(original > solo),
    )


def _pair(job):
    case, step, entrants, row = job
    seat = int(row["seatA"])
    a, b = entrants

    def play(opponent):
        players = [new_agent(a), opponent]
        if seat == 1:
            players.reverse()
        return Arena(*case).run(players, step)

    original = play(new_agent(b))
    for side, score in (("A", original[seat]), ("B", original[1 - seat])):
        for name, value in score.items():
            key = f"{side}_{name}"
            if row.get(key) != str(value):
                raise ValueError(
                    f"Replay mismatch for {key} on board {row['board']}, "
                    f"repeat {row['repeat']}, seat A={seat}"
                )
    solo = play(_finish)
    return row["group"], row["board"], _changes(original[seat], solo[seat])


def _summarize(pairs):
    counts = defaultdict(Counter)
    boards = defaultdict(set)
    for group, board, changes in pairs:
        counts[group].update(changes)
        boards[group].add(board)
    total = Counter()
    for group, metrics in counts.items():
        metrics["boards"] = len(boards[group])
        total.update(metrics)
    return {"aggregate": dict(total), "by_stratum": dict(counts)}


def ablate(folder, jobs=1):
    if jobs < 1:
        raise ValueError("jobs must be positive")
    meta, rows = load(folder)
    step, entrants = meta["step_ms"], meta["entrants"]
    if type(step) is not int or step <= 0:
        raise ValueError("Ablation requires a fixed clock")
    if len(entrants) != 2 or any(name not in POLICIES for name in entrants):
        raise ValueError("Ablation requires two built-in policies")
    tasks = ((meta["cases"][int(r["board"])], step, entrants, r) for r in rows)
    if jobs == 1:
        result = _summarize(map(_pair, tasks))
    else:
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            result = _summarize(pool.map(_pair, tasks))
    return dict(commitment=hash_obj(meta), entrants=entrants, step_ms=step,
                repeats=meta["repeats"], **result)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder")
    parser.add_argument("--jobs", type=int, default=1)
    args = parser.parse_args(argv)
    try:
        result = ablate(args.folder, args.jobs)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
