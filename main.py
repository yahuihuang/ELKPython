import os
import esmodule
from elasticsearch import Elasticsearch

if __name__ == "__main__":
    CLOUD_ID = os.environ.get("ELASTIC_CLOUD_ID", "")
    API_KEY = os.environ.get("ELASTIC_API_KEY", "")

    es_client = Elasticsearch(cloud_id=CLOUD_ID, api_key=API_KEY)

    print(es_client.info())

    result = esmodule.insert_es_index(es_client)
    print(result)

    total, hits = esmodule.queryAll(es_client, "test-index")
    print("Got %d Hits:" % total)
    for hit in hits:
        print("%(timestamp)s %(author)s: %(text)s" % hit["_source"])
