"""Tests for the LangChain-based LLM layer in the query engine."""

from unittest.mock import MagicMock, Mock, patch

import pytest
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from src.core.exceptions import QueryGenerationError
from src.core.query_engine import SimpleQueryEngine
from src.core.simple_text_to_mql import SimpleTextToMQL

JSON_COUNT = '{"collection": "users", "operation": "count", "filter": {}}'


def thinking_message(text):
    return AIMessage(content=[
        {"type": "thinking", "thinking": "", "signature": "x"},
        {"type": "text", "text": text},
    ])


@pytest.fixture
def engine():
    with patch("src.core.query_engine.MongoClient") as mongo, \
         patch("src.core.query_engine.init_chat_model") as init, \
         patch("src.core.query_engine.RedisCache"):
        mongo.return_value.server_info.return_value = {"ok": 1}
        eng = SimpleQueryEngine("mongodb://localhost:27017/", "db")
        eng.init_mock = init
        yield eng


def test_init_chat_model_called_with_provider_neutral_args(engine):
    engine.init_mock.assert_called_once_with(
        "claude-haiku-5-5", model_provider="anthropic", max_tokens=16000)
    for forbidden in ("temperature", "top_p", "top_k", "thinking", "api_key"):
        assert forbidden not in engine.init_mock.call_args.kwargs


def test_api_key_passed_through_when_given():
    with patch("src.core.query_engine.MongoClient"), \
         patch("src.core.query_engine.init_chat_model") as init, \
         patch("src.core.query_engine.RedisCache"):
        SimpleQueryEngine("mongodb://x/", "db", llm_api_key="secret")
    assert init.call_args.kwargs["api_key"] == "secret"


def test_text_extracted_by_type_after_thinking_block(engine):
    engine.llm.invoke.return_value = thinking_message("hello")
    assert engine._complete("sys", "user") == "hello"


def test_complete_sends_system_then_human_message(engine):
    engine.llm.invoke.return_value = AIMessage(content="ok")
    engine._complete("sys", "user")
    msgs = engine.llm.invoke.call_args.args[0]
    assert isinstance(msgs[0], SystemMessage) and msgs[0].content == "sys"
    assert isinstance(msgs[1], HumanMessage) and msgs[1].content == "user"


def test_refusal_raises(engine):
    engine.llm.invoke.return_value = AIMessage(content="no", response_metadata={"stop_reason": "refusal"})
    with pytest.raises(QueryGenerationError, match="declined"):
        engine._complete("sys", "user")


def test_empty_text_raises_and_mentions_stop_reason(engine):
    engine.llm.invoke.return_value = AIMessage(
        content=[{"type": "thinking", "thinking": "", "signature": "x"}],
        response_metadata={"stop_reason": "max_tokens"})
    with pytest.raises(QueryGenerationError, match="max_tokens"):
        engine._complete("sys", "user")


def test_invoke_exception_wrapped(engine):
    engine.llm.invoke.side_effect = RuntimeError("boom")
    with pytest.raises(QueryGenerationError, match="boom"):
        engine._complete("sys", "user")


def test_question_only_in_human_message(engine):
    engine.llm.invoke.return_value = thinking_message(JSON_COUNT)
    schemas = {"users": {"fields": {"name": {"types": ["str"], "sample_values": ["a"]}}, "total_documents": 1}}
    engine._generate_mql_query("how many zebras", schemas)
    system, human = engine.llm.invoke.call_args.args[0]
    assert human.content == "how many zebras"
    assert "zebras" not in system.content
    assert "Collection: users" in system.content


def test_summary_text_and_fallback(engine):
    engine.llm.invoke.return_value = thinking_message("Found 1 user.")
    assert engine._generate_natural_response("q", "m", [{"a": 1}]) == "Found 1 user."
    engine.llm.invoke.side_effect = RuntimeError("down")
    assert engine._generate_natural_response("q", "m", [{"a": 1}, {"a": 2}]) == "Found 2 result(s) for your query."


def test_chat_anthropic_payload_has_no_sampling_or_thinking_params():
    llm = ChatAnthropic(model="claude-haiku-5-5", api_key="dummy", max_tokens=16000)
    payload = llm._get_request_payload([SystemMessage("sys"), HumanMessage("user")])
    assert payload["model"] == "claude-haiku-5-5"
    assert payload["max_tokens"] == 16000
    for forbidden in ("temperature", "top_p", "top_k", "thinking"):
        assert forbidden not in payload


def test_test_connection_makes_no_model_call():
    with patch("src.core.simple_text_to_mql.SimpleQueryEngine") as eng_cls:
        engine = MagicMock()
        eng_cls.return_value = engine
        engine.db.list_collection_names.return_value = ["a"]
        engine.cache.get_cache_info.return_value = {"connected": True, "enabled": True, "host": "h"}
        proc = SimpleTextToMQL("mongodb://localhost:27017/", "db")
        result = proc.test_connection()
    engine.llm.invoke.assert_not_called()
    assert result["llm"] == {"connected": True, "provider": "anthropic",
                             "model": "claude-haiku-5-5", "probed": False}
    assert "openai" not in result
