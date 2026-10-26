"""Provider boundary. Retrying and auditing belong to the pipeline."""

from abc import ABC, abstractmethod
from collections import deque
from copy import deepcopy
import json
import math
import os
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


class TransportError(RuntimeError):
    """No usable provider response; messages never contain credentials."""


class InvalidJSONError(ValueError):
    pass


def parse_object(raw):
    def finite_float(text):
        value = float(text)
        if not math.isfinite(value):
            raise InvalidJSONError('non_finite_json_number')
        return value

    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise InvalidJSONError('duplicate_json_key')
            result[key] = value
        return result

    def constant(value):
        raise InvalidJSONError('non_finite_json_number')

    try:
        value = json.loads(raw, object_pairs_hook=pairs, parse_constant=constant, parse_float=finite_float)
    except (TypeError, ValueError) as exc:
        raise InvalidJSONError('invalid_json') from exc
    if not isinstance(value, dict):
        raise InvalidJSONError('json_object_required')
    return value


class LLMClient(ABC):
    provider = 'abstract'

    def __init__(self, model, timeout=60, api_key=''):
        if not isinstance(model, str) or not model.strip():
            raise ValueError('LLM_MODEL is required')
        if not math.isfinite(timeout) or timeout <= 0:
            raise ValueError('Timeout must be positive and finite')
        self.model = model.strip()
        self.timeout = timeout
        self._api_key = api_key
        self.last_raw = None
        self.last_metadata = {}

    def reset_response(self):
        self.last_raw = None
        self.last_metadata = {}

    @abstractmethod
    def complete(self, system, user, schema):
        """Return a JSON object. Retain original content in last_raw."""


class OllamaLLMClient(LLMClient):
    provider = 'ollama'

    def __init__(self, model, timeout=60, api_key='', base_url='http://127.0.0.1:11434'):
        super().__init__(model, timeout, api_key)
        parsed = urlsplit(base_url)
        if parsed.scheme not in ('http', 'https') or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ValueError('Invalid Ollama base URL; credentials belong in LLM_API_KEY')
        self.base_url = base_url.rstrip('/')

    def complete(self, system, user, schema):
        self.reset_response()
        payload = {'model': self.model, 'stream': False, 'format': schema,
                   'options': {'temperature': 0},
                   'messages': [{'role': 'system', 'content': system},
                                {'role': 'user', 'content': user}]}
        headers = {'Content-Type': 'application/json'}
        if self._api_key:
            headers['Authorization'] = 'Bearer ' + self._api_key
        request = Request(self.base_url + '/api/chat',
                          data=json.dumps(payload, allow_nan=False).encode(), headers=headers, method='POST')
        try:
            with urlopen(request, timeout=self.timeout) as response:
                envelope = json.loads(response.read().decode('utf-8'))
            self.last_raw = envelope['message']['content']
            self.last_metadata = {key: envelope.get(key) for key in
                                  ('model', 'done', 'done_reason', 'eval_count', 'prompt_eval_count')}
        except (HTTPError, URLError, TimeoutError, OSError, ValueError, KeyError, TypeError) as exc:
            raise TransportError('ollama_transport_error') from exc
        return parse_object(self.last_raw)


class FakeLLMClient(LLMClient):
    """Fixed responses/exceptions, consumed once each; never calls a network."""
    provider = 'fake'

    def __init__(self, responses, model='fake-fixed', timeout=60, api_key=''):
        super().__init__(model, timeout, api_key)
        self.responses = deque(deepcopy(list(responses)))
        self.calls = []

    def complete(self, system, user, schema):
        self.reset_response()
        self.calls.append({'system': system, 'user': user, 'schema': deepcopy(schema), 'model': self.model})
        if not self.responses:
            raise TransportError('fake_responses_exhausted')
        response = self.responses.popleft()
        if isinstance(response, Exception):
            raise response
        self.last_raw = response if isinstance(response, str) else json.dumps(response, allow_nan=False)
        self.last_metadata = {'model': self.model, 'done_reason': 'fake_fixed_response'}
        return parse_object(self.last_raw)


def client_from_env():
    provider = os.environ.get('LLM_PROVIDER', 'ollama').strip().lower()
    if provider != 'ollama':
        raise ValueError('Unsupported LLM_PROVIDER; only ollama is implemented')
    return OllamaLLMClient(model=os.environ.get('LLM_MODEL', ''),
                          timeout=float(os.environ.get('LLM_TIMEOUT_S', '60')),
                          api_key=os.environ.get('LLM_API_KEY', ''),
                          base_url=os.environ.get('LLM_BASE_URL', 'http://127.0.0.1:11434'))
