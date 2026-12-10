"""LLM gateway tests (task 2.2). No network: httpx.MockTransport or monkeypatching."""

import os

import httpx
import pytest
from mansoub import llm
from mansoub.llm import LLMUnavailable, chat, chat_with

FIXTURE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "new_cairo")

MESSAGES = [{"role": "user", "content": "hello"}]
RESPONSE = {"choices": [{"message": {"content": "hi"}}]}


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setenv("MANSOUB_DATA_DIR", FIXTURE_DIR)
    monkeypatch.setenv("LLM_API_KEY", "test-key-123")
    monkeypatch.setenv("LLM_MODEL", "test-model")
    monkeypatch.setenv("LLM_CACHE_MODE", "off")
    monkeypatch.delenv("LLM_BASE_URL", raising=False)
    monkeypatch.delenv("LLM_TIMEOUT_S", raising=False)


def _install(monkeypatch, handler):
    transport = httpx.MockTransport(handler)
    real_client = httpx.Client

    def factory(*args, **kwargs):
        kwargs["transport"] = transport
        return real_client(*args, **kwargs)

    monkeypatch.setattr(httpx, "Client", factory)


def _ok(request):
    assert request.url.path.endswith("/chat/completions")
    return httpx.Response(200, json=RESPONSE)


def test_off_mode_posts_and_returns_json(monkeypatch, capsys):
    _install(monkeypatch, _ok)
    assert chat(MESSAGES) == RESPONSE
    out = capsys.readouterr().out
    assert "test-key-123" not in out


def test_missing_key_raises_without_network(monkeypatch):
    monkeypatch.delenv("LLM_API_KEY")
    _install(monkeypatch, lambda request: (_ for _ in ()).throw(AssertionError("network used")))
    with pytest.raises(LLMUnavailable):
        chat(MESSAGES)


def test_non_200_raises(monkeypatch):
    _install(monkeypatch, lambda request: httpx.Response(500, json={"error": "x"}))
    with pytest.raises(LLMUnavailable):
        chat(MESSAGES)


def test_invalid_json_raises(monkeypatch):
    _install(monkeypatch, lambda request: httpx.Response(200, content=b"not json"))
    with pytest.raises(LLMUnavailable):
        chat(MESSAGES)


def test_record_then_replay_without_network(monkeypatch, tmp_path):
    monkeypatch.setattr(llm, "CACHE_DIR", str(tmp_path))
    monkeypatch.setenv("LLM_CACHE_MODE", "record")
    _install(monkeypatch, _ok)
    assert chat(MESSAGES) == RESPONSE
    assert len([p for p in os.listdir(str(tmp_path)) if p.endswith(".json")]) == 1

    monkeypatch.setenv("LLM_CACHE_MODE", "replay")

    def _boom(request):
        raise AssertionError("network used in replay mode")

    _install(monkeypatch, _boom)
    assert chat(MESSAGES) == RESPONSE


def test_replay_miss_raises(monkeypatch, tmp_path):
    monkeypatch.setattr(llm, "CACHE_DIR", str(tmp_path))
    monkeypatch.setenv("LLM_CACHE_MODE", "replay")

    def _boom(request):
        raise AssertionError("network used in replay mode")

    _install(monkeypatch, _boom)
    with pytest.raises(LLMUnavailable):
        chat(MESSAGES)


def test_replay_falls_back_to_demo_dir(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(llm, "CACHE_DIR", str(tmp_path))
    monkeypatch.setenv("LLM_CACHE_MODE", "record")
    _install(monkeypatch, _ok)
    assert chat(MESSAGES) == RESPONSE
    key = llm._cache_key("test-model", MESSAGES, None, False)
    recorded = os.path.join(str(tmp_path), f"{key}.json")
    assert os.path.isfile(recorded)
    demo_dir = os.path.join(str(tmp_path), "demo")
    os.makedirs(demo_dir)
    os.rename(recorded, os.path.join(demo_dir, os.path.basename(recorded)))

    monkeypatch.setenv("LLM_CACHE_MODE", "replay")

    def _boom(request):
        raise AssertionError("network used in replay mode")

    _install(monkeypatch, _boom)
    assert chat(MESSAGES) == RESPONSE
    assert "test-key-123" not in capsys.readouterr().out


def test_api_key_is_stripped_in_header(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "  spaced-key  ")

    def _check(request):
        assert request.headers["authorization"] == "Bearer spaced-key"
        return httpx.Response(200, json=RESPONSE)

    _install(monkeypatch, _check)
    assert chat(MESSAGES) == RESPONSE


def test_json_mode_changes_cache_key():
    assert llm._cache_key("m", MESSAGES, None, False) != llm._cache_key("m", MESSAGES, None, True)


def test_replay_mode_counts_as_configured_without_key(monkeypatch):
    monkeypatch.setenv("LLM_MODEL", "m")
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.setenv("LLM_CACHE_MODE", "off")
    assert not llm.llm_configured()
    monkeypatch.setenv("LLM_CACHE_MODE", "replay")
    assert llm.llm_configured()
    monkeypatch.delenv("LLM_MODEL")
    assert not llm.llm_configured()


def test_pinned_cache_keys_unchanged():
    """Cache keys computed prior to adding chat_with must stay byte-identical."""
    fixed_msgs = [{"role": "user", "content": "hello world"}]
    fixed_tools = [{"type": "function", "function": {"name": "foo"}}]
    assert llm._cache_key("gpt-test", fixed_msgs, None, False) == (
        "5e7ba56632b7bf8b2bc4962aca573fc9378c3c8c963a45bd3392ee3ce7d16b63"
    )
    assert llm._cache_key("gpt-test", fixed_msgs, fixed_tools, True) == (
        "96ca4070d2d6d0d3e9a7b5120bf8b9a7afad34e01791f9928621eb02a2ff22bc"
    )


def test_chat_with_sends_custom_headers_and_never_logs_key(monkeypatch, capsys):
    seen = {}

    def _check(request):
        seen["url"] = str(request.url)
        seen["auth"] = request.headers["authorization"]
        seen["session"] = request.headers.get("x-opencode-session")
        seen["body"] = request.content.decode("utf-8")
        return httpx.Response(200, json=RESPONSE)

    _install(monkeypatch, _check)
    result = chat_with(
        base_url="https://opencode.ai/inference/go/openai/v1",
        api_key="  secret-council-key  ",
        model="qwen3.8-flash",
        messages=MESSAGES,
        json_mode=True,
        headers={"x-opencode-session": "mansoub-council-c-1234567890ab"},
    )
    assert result == RESPONSE
    assert seen["url"] == "https://opencode.ai/inference/go/openai/v1/chat/completions"
    assert seen["auth"] == "Bearer secret-council-key"
    assert seen["session"] == "mansoub-council-c-1234567890ab"
    assert '"response_format":{"type":"json_object"}' in seen["body"].replace(" ", "")
    assert "secret-council-key" not in capsys.readouterr().out


def test_chat_with_headers_do_not_enter_cache_key(monkeypatch, tmp_path):
    monkeypatch.setattr(llm, "CACHE_DIR", str(tmp_path))
    monkeypatch.setenv("LLM_CACHE_MODE", "record")
    _install(monkeypatch, _ok)
    assert (
        chat_with(
            base_url="https://example.test/v1",
            api_key="k-secret",
            model="kimi-k3",
            messages=MESSAGES,
            json_mode=True,
            headers={"x-opencode-session": "mansoub-council-c-aaaaaaaaaaaa"},
        )
        == RESPONSE
    )

    monkeypatch.setenv("LLM_CACHE_MODE", "replay")

    def _boom(request):
        raise AssertionError("network used in replay mode")

    _install(monkeypatch, _boom)
    assert (
        chat_with(
            base_url="https://example.test/v1",
            api_key="",
            model="kimi-k3",
            messages=MESSAGES,
            json_mode=True,
            headers={"x-opencode-session": "mansoub-council-c-bbbbbbbbbbbb"},
        )
        == RESPONSE
    )


def test_chat_with_missing_key_raises_without_network(monkeypatch):
    _install(monkeypatch, lambda request: (_ for _ in ()).throw(AssertionError("network used")))
    with pytest.raises(LLMUnavailable):
        chat_with(base_url="https://example.test/v1", api_key="", model="kimi-k3", messages=MESSAGES)

