"""Reuse existing strict parser and application Ollama transport."""
from explainer_core.llm_client import LLMClient, TransportError, parse_object


class FrameworkOllamaClient(LLMClient):
    provider = 'app_ollama'

    def __init__(self, model, timeout=120, *, transport=None, num_ctx=4096,
                 num_predict=512, keep_alive='5m'):
        super().__init__(model, timeout)
        if not isinstance(num_ctx, int) or num_ctx <= 0 or not isinstance(num_predict, int) or num_predict <= 0:
            raise ValueError('positive context/output budgets required')
        if transport is None:
            from lab.llm import OllamaClient
            transport = OllamaClient()
        self.transport = transport
        self.num_ctx = num_ctx
        self.num_predict = num_predict
        self.keep_alive = keep_alive

    def complete(self, system, user, schema):
        self.reset_response()
        payload = {'model': self.model, 'stream': False, 'think': False,
                   'format': schema, 'keep_alive': self.keep_alive,
                   'options': {'temperature': 0, 'seed': 42, 'num_ctx': self.num_ctx,
                               'num_predict': self.num_predict},
                   'messages': [{'role': 'system', 'content': system},
                                {'role': 'user', 'content': user}]}
        try:
            response = self.transport.chat(payload, self.timeout)
            self.last_raw = response['message']['content']
            self.last_metadata = {key: response.get(key) for key in
                                  ('model', 'done_reason', 'eval_count', 'prompt_eval_count')}
        except Exception as exc:
            raise TransportError('app_ollama_transport_failed') from exc
        return parse_object(self.last_raw)
