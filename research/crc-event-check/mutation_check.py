"""Negative controls for event_check. Run from the pinned CRC Arena checkout."""
from event_check import PANEL, Observer, new_agent, reconstruct
import json


def main():
    if not __debug__:
        raise SystemExit("Use Python with assertions enabled.")
    edits = {}
    for case in json.loads(PANEL.read_text())["cases"]:
        a = Observer(*case)
        a.run([new_agent("hybrid"), new_agent("repair")], 300)
        if not a.cancelled or not any(r[1] == "timeout" for r in a.replies.values()):
            continue
        reconstruct(a)

        def replace(label, target, index, value):
            original = target[index]
            try:
                target[index] = value
                try:
                    reconstruct(a)
                except AssertionError:
                    edits[label] = "rejected"
                else:
                    raise RuntimeError("Undetected mutation: "+label)
            finally:
                target[index] = original

        arrival = a.incoming[0]
        replace("wrong arrival time", a.incoming, 0, (arrival[0]+1, *arrival[1:]))
        service = a.processed[0]
        replace("wrong commit time", a.processed, 0, (service[0]-1, *service[1:]))
        key = next(k for k,v in a.replies.items() if v[1] == "timeout")
        replace("lost reply reported as success", a.replies, key, (a.replies[key][0], "ok", None))
        row = a.decisions[2][0]
        replace("wrong cached snapshot time", a.decisions[2], 0, (*row[:-1], (1, *row[-1][1:])))
        replace("wrong cancellation", a.cancelled, 0, None)
        old = a.students[35].held
        try:
            a.students[35].held = old | {"spurious"}
            try:
                reconstruct(a)
            except AssertionError:
                edits["extra background holding"] = "rejected"
            else:
                raise RuntimeError("Undetected mutation of final holdings")
        finally:
            a.students[35].held = old
        reconstruct(a)
        print(json.dumps(dict(case=case, edits=edits), indent=2))
        return
    raise RuntimeError("No qualifying leg")


if __name__ == "__main__":
    main()
