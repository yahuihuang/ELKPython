import pytest
from unittest.mock import MagicMock
from datetime import datetime
from elasticsearch import ConnectionError, NotFoundError

import esmodule


def make_not_found_error():
    meta = MagicMock()
    return NotFoundError("index missing", meta, {})


# ---------------------------------------------------------------------------
# insert_es_index
# ---------------------------------------------------------------------------

def make_es_client(result="created"):
    client = MagicMock()
    client.index.return_value = {"result": result}
    return client


class TestInsertEsIndex:
    def test_returns_result_on_success(self):
        client = make_es_client("created")
        assert esmodule.insert_es_index(client) == "created"

    def test_calls_correct_index(self):
        client = make_es_client()
        esmodule.insert_es_index(client)
        call_kwargs = client.index.call_args
        assert call_kwargs.kwargs["index"] == "test-index"

    def test_document_has_required_fields(self):
        client = make_es_client()
        esmodule.insert_es_index(client)
        doc = client.index.call_args.kwargs["document"]
        assert "author" in doc
        assert "text" in doc
        assert "timestamp" in doc

    def test_document_timestamp_is_datetime(self):
        client = make_es_client()
        esmodule.insert_es_index(client)
        doc = client.index.call_args.kwargs["document"]
        assert isinstance(doc["timestamp"], datetime)

    def test_returns_updated_when_document_updated(self):
        client = make_es_client("updated")
        assert esmodule.insert_es_index(client) == "updated"

    def test_raises_runtime_error_on_connection_error(self):
        client = MagicMock()
        client.index.side_effect = ConnectionError("unreachable")
        with pytest.raises(RuntimeError, match="Failed to insert document"):
            esmodule.insert_es_index(client)

    def test_raises_runtime_error_on_not_found(self):
        client = MagicMock()
        client.index.side_effect = make_not_found_error()
        with pytest.raises(RuntimeError, match="Failed to insert document"):
            esmodule.insert_es_index(client)

    def test_original_exception_is_chained(self):
        client = MagicMock()
        original = ConnectionError("unreachable")
        client.index.side_effect = original
        with pytest.raises(RuntimeError) as exc_info:
            esmodule.insert_es_index(client)
        assert exc_info.value.__cause__ is original


# ---------------------------------------------------------------------------
# queryAll
# ---------------------------------------------------------------------------

def make_search_response(hits):
    """Build a minimal Elasticsearch search response dict."""
    return {
        "hits": {
            "total": {"value": len(hits)},
            "hits": [{"_source": h} for h in hits],
        }
    }


SAMPLE_HITS = [
    {"timestamp": "2024-01-01T00:00:00", "author": "alice", "text": "hello"},
    {"timestamp": "2024-01-02T00:00:00", "author": "bob", "text": "world"},
]


class TestQueryAll:
    def test_returns_total_and_hits(self):
        client = MagicMock()
        client.search.return_value = make_search_response(SAMPLE_HITS)
        total, hits = esmodule.queryAll(client, "test-index")
        assert total == 2
        assert len(hits) == 2

    def test_calls_correct_index(self):
        client = MagicMock()
        client.search.return_value = make_search_response([])
        esmodule.queryAll(client, "my-index")
        client.search.assert_called_once_with(
            index="my-index", query={"match_all": {}}
        )

    def test_uses_match_all_query(self):
        client = MagicMock()
        client.search.return_value = make_search_response([])
        esmodule.queryAll(client, "any-index")
        call_kwargs = client.search.call_args.kwargs
        assert call_kwargs["query"] == {"match_all": {}}

    def test_empty_index_returns_zero_hits(self):
        client = MagicMock()
        client.search.return_value = make_search_response([])
        total, hits = esmodule.queryAll(client, "empty-index")
        assert total == 0
        assert hits == []

    def test_hit_sources_are_preserved(self):
        client = MagicMock()
        client.search.return_value = make_search_response(SAMPLE_HITS)
        _, hits = esmodule.queryAll(client, "test-index")
        sources = [h["_source"] for h in hits]
        assert sources[0]["author"] == "alice"
        assert sources[1]["author"] == "bob"

    def test_raises_runtime_error_on_connection_error(self):
        client = MagicMock()
        client.search.side_effect = ConnectionError("unreachable")
        with pytest.raises(RuntimeError, match="Failed to query index"):
            esmodule.queryAll(client, "test-index")

    def test_raises_runtime_error_on_not_found(self):
        client = MagicMock()
        client.search.side_effect = make_not_found_error()
        with pytest.raises(RuntimeError, match="Failed to query index 'test-index'"):
            esmodule.queryAll(client, "test-index")

    def test_original_exception_is_chained(self):
        client = MagicMock()
        original = make_not_found_error()
        client.search.side_effect = original
        with pytest.raises(RuntimeError) as exc_info:
            esmodule.queryAll(client, "test-index")
        assert exc_info.value.__cause__ is original

    def test_single_hit(self):
        client = MagicMock()
        hit = {"timestamp": "2024-06-01T12:00:00", "author": "carol", "text": "single"}
        client.search.return_value = make_search_response([hit])
        total, hits = esmodule.queryAll(client, "test-index")
        assert total == 1
        assert hits[0]["_source"]["author"] == "carol"
