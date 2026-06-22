from datetime import datetime
from elasticsearch import ConnectionError, NotFoundError


def insert_es_index(es_client):
    doc = {
        'author': 'author_name',
        'text': 'Interensting content...',
        'timestamp': datetime.now(),
    }
    try:
        resp = es_client.index(index="test-index", document=doc)
        return resp['result']
    except (ConnectionError, NotFoundError) as e:
        raise RuntimeError(f"Failed to insert document: {e}") from e


def queryAll(es_client, es_index):
    try:
        resp = es_client.search(index=es_index, query={"match_all": {}})
    except (ConnectionError, NotFoundError) as e:
        raise RuntimeError(f"Failed to query index '{es_index}': {e}") from e

    total = resp['hits']['total']['value']
    hits = resp['hits']['hits']
    return total, hits
