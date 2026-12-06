"""Cliente de chat configurable y errores seguros (sin cuerpos HTTP ni credenciales)."""
import os
import httpx


class LLMError(RuntimeError):
    messages = {
        'timeout': 'Se excedió el tiempo de respuesta del modelo de lenguaje.',
        'connection': 'No se pudo conectar con el modelo de lenguaje. Verifica Ollama.',
        'model_or_endpoint_missing': 'El modelo o endpoint no está disponible. Verifica ollama list y la URL.',
        'authentication': 'El proveedor rechazó la autenticación.',
        'provider_error': 'El proveedor del modelo de lenguaje devolvió un error.',
        'invalid_response': 'El modelo de lenguaje devolvió una respuesta inválida.',
        'llm_error': 'No se pudo consultar el modelo de lenguaje.',
    }

    def __init__(self, code='llm_error'):
        self.code = code if code in self.messages else 'llm_error'
        self.public_message = self.messages[self.code]
        super().__init__(self.public_message)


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
        except httpx.TimeoutException as exc:
            raise LLMError('timeout') from exc
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            code = ('model_or_endpoint_missing' if status == 404 else
                    'authentication' if status in (401, 403) else 'provider_error')
            raise LLMError(code) from exc
        except httpx.RequestError as exc:
            raise LLMError('connection') from exc
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise LLMError('invalid_response') from exc
