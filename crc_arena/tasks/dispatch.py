"""Parcel Dispatch v1. Standalone example for the two-seat benchmark API."""
import random

API = 1
BASELINES = ("first", "greedy", "nearest")
SCORE = ("complete", "value", "delivered")
HORIZON = 24_000
POLL = 500
LIMITS = {"waves": (1, 12), "batch": (1, 6), "window_ms": (1000, HORIZON),
          "target": (1, 16)}


def validate(config):
    if type(config) is not dict or config.keys() != LIMITS.keys():
        raise ValueError("dispatch requires waves, batch, window_ms and target")
    for k, (lo, hi) in LIMITS.items():
        if type(config[k]) is not int or not lo <= config[k] <= hi:
            raise ValueError(f"{k} must be an integer in [{lo}, {hi}]")
    if config["target"] > config["waves"] * config["batch"]:
        raise ValueError("target exceeds total order supply")


def prompt(config, step_ms):
    validate(config)
    return (
        "You are one of two couriers on a 5x5 grid. Complete at least target deliveries, "
        "then maximize total value, then number delivered. Compare these three fields "
        "lexicographically even when both miss target. You see your position, delivered "
        "count, value, last status and currently released unclaimed, unexpired orders. "
        "More may appear. Times are in milliseconds. Reply with exactly one JSON object "
        '{"op":"take","id":"P1234"} using a visible id, {"op":"wait"} or {"op":"finish"}. '
        f"Each decision costs {step_ms} ms. A take reserves one parcel when it arrives. "
        "Earliest feasible request wins, simultaneous feasible requests for one parcel "
        "use a seeded fair tie break. A trip succeeds only if t + step_ms + trip_ms "
        "<= due. All due times are at or before deadline. trip_ms is 250 plus 300 times "
        "Manhattan distance from your position via pickup to drop. You are busy until "
        "delivery and then start the next trip from drop. "
        "Wait, invalid, too late or already taken incur an extra 500 ms before retry. "
        "Finish ends your shift. No new request can arrive at or after deadline."
    )


def policy(name):
    if name not in BASELINES:
        raise ValueError("unknown dispatch policy")

    def act(obs):
        available = [p for p in obs["orders"]
                     if obs["t"] + obs["step_ms"] + p["trip_ms"] <= p["due"]]
        if not available:
            return {"op": "wait"}
        if name == "greedy":
            job = max(available, key=lambda p: (p["value"], -p["trip_ms"]))
        elif name == "nearest":
            job = min(available, key=lambda p: (p["trip_ms"], -p["value"]))
        else:
            job = available[0]
        return {"op": "take", "id": job["id"]}

    return act


def _generate(config, seed):
    draw = random.Random(seed)
    ids = iter(draw.sample(range(1000, 10000), config["waves"] * config["batch"]))
    cells = [(x, y) for x in range(5) for y in range(5)]
    orders = {}
    for wave in range(config["waves"]):
        release = HORIZON * wave // config["waves"]
        due = min(release + config["window_ms"], HORIZON)
        for _ in range(config["batch"]):
            pickup, drop = draw.sample(cells, 2)
            orders[f"P{next(ids)}"] = dict(release=release, pickup=pickup, drop=drop,
                                           due=due, value=draw.randint(2, 14))
    return orders


def _distance(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def _visible(orders, position, now):
    offers = []
    for code, p in orders.items():
        if p["release"] <= now < p["due"]:
            pickup, drop = p["pickup"], p["drop"]
            distance = _distance(position, pickup) + _distance(pickup, drop)
            offers.append(dict(id=code, pickup=list(pickup), drop=list(drop),
                               due=p["due"], value=p["value"], trip_ms=250+300*distance))
    return offers


def _parse(reply, trips):
    if type(reply) is dict:
        if set(reply) == {"op"} and reply["op"] in ("wait", "finish"):
            return reply["op"], None
        if (set(reply) == {"op", "id"} and reply["op"] == "take" and
                type(reply["id"]) is str and reply["id"] in trips):
            return "take", reply["id"]
    return "invalid", None


def play(config, seed, players, step_ms):
    """Process reservations before observations when timestamps coincide."""
    validate(config)
    if type(step_ms) is not int or not 1 <= step_ms <= 30_000:
        raise ValueError("expected a step_ms in [1, 30000]")
    if len(players) != 2 or not all(callable(player) for player in players):
        raise ValueError("expected two couriers")
    orders = _generate(config, seed)
    # The tie draw depends only on seed and timestamp. One simultaneous
    # conflict is possible at any instant since each courier has one request.
    states = [dict(position=(2, 2), delivered=0, value=0, last="start") for _ in players]
    metrics = [dict(actions=0, invalid=0, taken=0, late=0, waits=0,
                    travel_ms=0, charged_ms=0) for _ in players]
    ready = [0, 0]
    pending = [None, None]
    while (now := min(ready)) < HORIZON:
        arriving = [i for i in range(2) if ready[i] == now and pending[i] is not None]
        if len(arriving) == 2 and random.Random(f"tie:{seed}:{now}").getrandbits(1):
            arriving.reverse()
        for i in arriving:
            op, code, trip = pending[i]
            pending[i] = None
            if op == "finish":
                ready[i] = HORIZON
                continue
            if op == "take":
                if code not in orders:
                    op = "taken"
                elif now + trip > orders[code]["due"]:
                    op = "late"
                else:
                    order = orders.pop(code)
                    # Only private state changes during a committed trip.
                    # No observation or final score can see it before arrival.
                    st = states[i]
                    st["position"] = order["drop"]
                    st["value"] += order["value"]
                    st["delivered"] += 1
                    st["last"] = "delivered"
                    metrics[i]["travel_ms"] += trip
                    ready[i] = now + trip
                    continue
            states[i]["last"] = op
            metrics[i]["waits" if op == "wait" else op] += 1
            ready[i] = now + POLL

        for i in range(2):
            if ready[i] != now:
                continue
            st = states[i]
            visible = _visible(orders, st["position"], now)
            trips = {p["id"]: p["trip_ms"] for p in visible}
            obs = dict(t=now, deadline=HORIZON, target=config["target"], step_ms=step_ms,
                       position=list(st["position"]), delivered=st["delivered"],
                       value=st["value"], last=st["last"], orders=visible)
            op, code = _parse(players[i](obs), trips)
            metrics[i]["actions"] += 1
            metrics[i]["charged_ms"] += step_ms
            pending[i] = (op, code, trips.get(code))
            ready[i] = now + step_ms

    results = []
    for st, counts in zip(states, metrics):
        n = st["delivered"]
        results.append(dict(score=[int(n >= config["target"]), st["value"], n],
                            metrics=counts))
    return results
