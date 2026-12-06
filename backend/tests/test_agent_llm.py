import httpx
import pytest
from app.services.agent_llm import ChatModel, LLMError


@pytest.mark.parametrize('status,code', [(404, 'model_or_endpoint_missing'), (401, 'authentication'),
                                         (403, 'authentication'), (500, 'provider_error')])
def test_http_errors(monkeypatch, status, code):
    def post(url, **kwargs):
        return httpx.Response(status, request=httpx.Request('POST', url))
    monkeypatch.setattr(httpx, 'post', post)
    with pytest.raises(LLMError) as exc:
        ChatModel().complete('system', 'user')
    assert exc.value.code == code


@pytest.mark.parametrize('exception,code', [(httpx.ReadTimeout, 'timeout'), (httpx.ConnectError, 'connection')])
def test_transport_errors(monkeypatch, exception, code):
    def post(url, **kwargs):
        raise exception('secret should not surface')
    monkeypatch.setattr(httpx, 'post', post)
    with pytest.raises(LLMError) as exc:
        ChatModel().complete('system', 'user')
    assert exc.value.code == code
    assert 'secret' not in str(exc.value)


def test_invalid_response(monkeypatch):
    def post(url, **kwargs):
        return httpx.Response(200, json={'choices': []}, request=httpx.Request('POST', url))
    monkeypatch.setattr(httpx, 'post', post)
    with pytest.raises(LLMError) as exc:
        ChatModel().complete('system', 'user')
    assert exc.value.code == 'invalid_response'
