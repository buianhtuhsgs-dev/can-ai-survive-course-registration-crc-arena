"""One chat-completions model session for one leg of a trusted task.

Pass only the engine's public view for this seat. The connector knows no task
fields and copies no judge metadata into prompts. Each request includes the
system prompt, up to eight full observation/action pairs (the opening pair
and the seven most recent subsequent pairs), then the current observation.
Assistant messages are normalized to JSON. An unusable reply becomes {}.
The service URL and optional bearer token come only from the operator's
environment. No redirects, retries, external tools or cross-session state.
"""
from collections import deque
import os

from .catalog import normalize
from ..model_client import compact, decode, endpoint, post


class ConnectorError(RuntimeError):
    """The judge cannot score this run because a connector operation failed."""


def _check_json(value):
    # json.dumps would quietly convert integer keys or tuples.
    if type(value) is dict:
        for key, child in value.items():
            if type(key) is not str:
                raise ValueError
            _check_json(child)
    elif type(value) is list:
        for child in value:
            _check_json(child)
    elif type(value) not in (str, int, float, bool, type(None)):
        raise ValueError


def _object_text(obj):
    if type(obj) is not dict:
        raise ValueError
    _check_json(obj)
    text = compact(obj)  # rejects non-finite numbers, including overflow
    text.encode('utf-8')  # reject unpaired surrogates before the next request
    return text


def _action(message):
    if message.get('tool_calls') or message.get('function_call') or message.get('refusal'):
        return {}
    text = message.get('content')
    if type(text) is not str:
        return {}
    try:
        obj = decode(text)
        _object_text(obj)
    except (TypeError, ValueError, RecursionError):
        return {}
    return normalize(obj)


def _envelope(raw):
    reply = decode(raw.decode('utf-8'))
    if type(reply) is not dict or reply.get('error') is not None:
        raise ValueError
    choices = reply.get('choices')
    if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
        raise ValueError
    message = choices[0].get('message')
    if type(message) is not dict or not any(
        k in message for k in ('content', 'refusal', 'tool_calls', 'function_call')
    ):
        raise ValueError
    return message, reply.get('usage')


class Model:
    """Construct afresh per seat and leg. The engine validates action semantics."""

    def __init__(self, side, prompt):
        if side not in ('A', 'B') or type(side) is not str:
            raise ConnectorError('Model side must be A or B')
        prefix = f'CRC_{side}_'
        try:
            if type(prompt) is not str or not prompt.strip():
                raise ValueError
            prompt.encode('utf-8')
            name = os.environ[prefix + 'MODEL']
            url = os.environ[prefix + 'URL']
            key = os.environ.get(prefix + 'KEY', '')
            if not name.strip() or not name.isprintable() or name.strip() != name:
                raise ValueError
            if not url.isprintable() or any(c.isspace() for c in url) or '\\' in url:
                raise ValueError
            if not key.isascii() or not key.isprintable() or any(c.isspace() for c in key):
                raise ValueError
            self._target = endpoint(url)
        except (KeyError, TypeError, ValueError):
            # Discard parsing exceptions, some of which embed private URL parts.
            raise ConnectorError(f'Invalid model configuration for seat {side}') from None
        self._name = name
        self._headers = {'Content-Type': 'application/json'}
        if key:
            self._headers['Authorization'] = 'Bearer ' + key
        self._start = [dict(role='system', content=prompt)]
        self._tail = deque(maxlen=14)
        self.usage = dict(calls=0, metered_calls=0, prompt_tokens=0, completion_tokens=0)

    def __call__(self, obs):
        try:
            current = dict(role='user', content=_object_text(obs))
        except (TypeError, ValueError, RecursionError):
            raise ConnectorError('Task observation must be a strict JSON object') from None
        messages = [*self._start, *self._tail, current]
        self.usage['calls'] += 1
        try:
            raw = post(self._target, self._headers, self._name, messages)
            message, usage = _envelope(raw)
        except Exception:
            # Never expose remote response bodies, credentials or network errors.
            raise ConnectorError('Model request failed or provider envelope was invalid') from None
        fields = ('prompt_tokens', 'completion_tokens')
        if isinstance(usage, dict) and all(
            type(usage.get(k)) is int and usage[k] >= 0 for k in fields
        ):
            self.usage['metered_calls'] += 1
            for key in fields:
                self.usage[key] += usage[key]
        action = _action(message)
        history = self._start if len(self._start) == 1 else self._tail
        history.extend([current, dict(role='assistant', content=compact(action))])
        return action
