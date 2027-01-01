"""Example trusted engine. Change the rules and accompanying tests together."""
import random

API = 1
BASELINES = ('first', 'spend')
SCORE = ('complete', 'wins', 'left')


def validate(config):
    """Reject typos and pathological sizes before launching the first game."""
    if (type(config) is not dict or set(config) != {'rounds', 'budget'} or
            any(type(n) is not int for n in config.values()) or
            not 2 <= config['rounds'] <= 20 or not 1 <= config['budget'] <= 100):
        raise ValueError('rounds must be 2..20 and budget 1..100')


def prompt(config, step_ms):
    return (
        'Win a strict majority of permits in simultaneous sealed bids. '
        'Each round costs one decision of %d simulated ms. Each side pays '
        'its own integer bid, even on a loss. Higher bid wins. Ties use a '
        'hidden fair coin. Reply only with {"bid":1} or another integer '
        'from zero through your remaining budget. Invalid bids count as zero. '
        'After all rounds compare majority, then wins, then unspent budget.'
    ) % step_ms


def policy(name):
    if name not in BASELINES:
        raise ValueError('unknown bidder')

    def choose(view):
        if name == 'first':
            return {'bid': min(1, view['left'])}
        return {'bid': view['left'] // view['rounds_left']}
    return choose


def play(config, seed, players, step_ms):
    """The judge passes fresh players, hidden seed and a validated config."""
    validate(config)
    rng = random.Random(seed)
    rounds = config['rounds']
    money = [config['budget']] * 2
    wins, errors = [0, 0], [0, 0]
    for t in range(rounds):
        bids = []
        for i, actor in enumerate(players):
            view = dict(t=t * step_ms, rounds=rounds, rounds_left=rounds-t,
                        left=money[i], wins=wins[i])
            act = actor(view)
            bid = act.get('bid')
            if set(act) != {'bid'} or type(bid) is not int or not 0 <= bid <= money[i]:
                errors[i] += 1
                bid = 0
            bids.append(bid)
        coin = rng.randrange(2)
        winner = coin if bids[0] == bids[1] else int(bids[1] > bids[0])
        wins[winner] += 1
        for i, bid in enumerate(bids):
            money[i] -= bid
    return [dict(score=[int(2*wins[i] > rounds), wins[i], money[i]],
                 metrics={'invalid': errors[i]}) for i in range(2)]
