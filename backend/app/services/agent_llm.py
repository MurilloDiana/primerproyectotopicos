"""Cliente de chat configurable; no contiene credenciales ni acceso a herramientas."""
import os
import httpx


class LLMError(RuntimeError):
    pass


class ChatModel:
    def __init__(self):
        self.base_url = os.getenv('AGENT_LLM_BASE_URL', 'http://127.0.0.1:11434/v1').rstrip('/')
        self.model = os.getenv('AGENT_LLM_MODEL', 'qwen2.5:7b')
        self.key = os.getenv('AGENT_LLM_API_KEY', '')

    def complete(self, system: str, user: str, *, json_mode: bool = False) -> str:
        payload = {'model': self.model, 'messages': [
            {'role': 'system', 'content': system}, {'role': 'user', 'content': user}],
            'temperature': 0, 'max_tokens': 700, 'stream': False}
        if json_mode:
            payload['response_format'] = {'type': 'json_object'}
        headers = {'Authorization': f'Bearer {self.key}'} if self.key else {}
        try:
            response = httpx.post(self.base_url + '/chat/completions', json=payload,
                                  headers=headers, timeout=httpx.Timeout(60, connect=5))
            response.raise_for_status()
            content = response.json()['choices'][0]['message']['content']
            if not isinstance(content, str) or not content.strip():
                raise ValueError('empty response')
            return content.strip()
        except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError) as exc:
            raise LLMError('No se pudo consultar el modelo de lenguaje') from exc
