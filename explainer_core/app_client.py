"""Adapter of the application's existing Ollama transport, with no model pull."""
import json
import os

from .llm_client import InvalidJSONError, LLMClient, TransportError, parse_object


def extract_object(raw):
    """Extract a single object or fenced object; never fix malformed JSON.

    Other surrounding prose is permitted but logged unchanged. Multiple JSON
    objects are rejected as ambiguous. Every extracted object is re-parsed by
    the strict parser (duplicates and nonfinite numbers forbidden).
    """
    if not isinstance(raw, str):
        raise InvalidJSONError('response_is_not_text')
    try:
        return parse_object(raw)
    except InvalidJSONError:
        pass
    candidates = []
    decoder = json.JSONDecoder()
    cursor = 0
    while cursor < len(raw):
        index = raw.find('{', cursor)
        if index < 0:
            break
        try:
            _, length = decoder.raw_decode(raw[index:])
        except ValueError as exc:
            # Never accept a valid nested fragment of a broken outer object.
            raise InvalidJSONError('broken_json_object') from exc
        candidates.append(parse_object(raw[index:index + length]))
        cursor = index + length
    if len(candidates) != 1:
        raise InvalidJSONError('missing_or_multiple_json_objects')
    return candidates[0]


class AppLLMClient(LLMClient):
    provider = 'app_ollama'

    def __init__(self, idea, transport=None, model=None, timeout=120, budget=320):
        if idea not in ('3.06', '4.09'):
            raise ValueError('Unsupported analysis idea')
        if model is None:
            model = os.environ.get('LLM_MODEL', '').strip()
            if not model:
                from model_workflow.review_v21 import profile
                model = profile(idea)['alias']
        super().__init__(model, timeout=timeout)
        if transport is None:
            from lab.llm import OllamaClient
            transport = OllamaClient()  # Existing loopback/address/proxy policy.
        self.transport = transport
        self.budget = budget

    def complete(self, system, user, schema):
        self.reset_response()
        payload = {'model': self.model, 'stream': False, 'keep_alive': 0, 'format': schema,
                   'options': {'temperature': 0, 'seed': 42, 'num_ctx': 4096, 'num_predict': self.budget},
                   'messages': [{'role': 'system', 'content': system}, {'role': 'user', 'content': user}]}
        try:
            response = self.transport.chat(payload, self.timeout)
            self.last_raw = response['message']['content']
            self.last_metadata = {key: response.get(key) for key in
                                  ('model', 'done_reason', 'eval_count', 'prompt_eval_count')}
        except Exception as exc:
            raise TransportError('app_llm_transport_failed') from exc
        return extract_object(self.last_raw)
