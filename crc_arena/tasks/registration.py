"""Registration task adapter. Every override is local to one new Arena."""
from dataclasses import replace

from ..contest import HERE, POLICIES, clock_text, value
from ..engine import Arena
from ..new_agents import new_agent
from ..worlds import DEADLINE, REGIMES

API = 1
BASELINES = POLICIES
SCORE = ("complete", "coverage", "earned")

_RATES = ("down", "lost", "releases")
_FIELDS = {"regime", "service_ms", "windows", "minimum_fraction", *_RATES}


def validate(config):
    """Reject ambiguous or misspelled overrides before building any board."""
    if type(config) is not dict or set(config) - _FIELDS:
        raise ValueError("registration requires an object with known config keys")
    regime = config.get("regime")
    if type(regime) is not str or regime not in REGIMES:
        raise ValueError("regime must be one of " + ", ".join(REGIMES))
    if "service_ms" in config:
        service = config["service_ms"]
        if type(service) is not int or not 1 <= service <= DEADLINE:
            raise ValueError(f"service_ms must be an integer in [1, {DEADLINE}]")
    for key in (*_RATES, "minimum_fraction"):
        if key in config:
            n = config[key]
            if type(n) not in (int, float) or not 0 <= n <= 1:
                raise ValueError(f"{key} must be a number in [0, 1]")
    windows = config.get("windows", [])
    if type(windows) is not list or len(windows) > 64:
        raise ValueError("windows must be a list of at most 64 intervals")
    last = 0
    for pair in windows:
        if (type(pair) is not list or len(pair) != 2
                or any(type(t) is not int for t in pair)
                or not last <= pair[0] < pair[1] <= DEADLINE):
            raise ValueError("windows require sorted, nonoverlapping [start, end] integer pairs")
        last = pair[1]


def prompt(config, step_ms):
    """Only the clock and rules are public. Hide the regime and future outages."""
    validate(config)
    return clock_text(step_ms) + "\n" + (HERE / "instructions.txt").read_text(encoding="utf8")


def policy(name):
    return new_agent(name)


def _arena(config, seed):
    validate(config)
    game = Arena(config["regime"], seed)
    overrides = {key: config[key] for key in _RATES if key in config}
    if "service_ms" in config:
        overrides["service"] = config["service_ms"]
    game.cfg = replace(game.cfg, **overrides)
    if "windows" in config:
        game.windows = [tuple(pair) for pair in config["windows"]]
    # The initial caches store holdings and free counts only. Minima are
    # read from the board on observation, so both players see the update.
    if "minimum_fraction" in config:
        for section in game.board.values():
            if section["min_size"] > 0:
                section["min_size"] = round(section["cap"] * config["minimum_fraction"])
    return game


def play(config, seed, players, step_ms):
    if type(step_ms) is not int or not 1 <= step_ms <= DEADLINE:
        raise ValueError(f"step_ms must be an integer in [1, {DEADLINE}]")
    if len(players) != 2 or not all(callable(player) for player in players):
        raise ValueError("registration requires two policies")
    # run() enforces the RC2 cutoff, cancellation and final state checks.
    results = _arena(config, seed).run(players, step_ms)
    return [
        {
            "score": list(value(result)),
            "metrics": {k: v for k, v in result.items() if k not in SCORE and k != "held"},
        }
        for result in results
    ]
