import json

import httpx
import respx

from app.models import Record
from app.services.index import SearchIndex


@respx.mock
async def test_opensearch_create_index_bulk_and_search():
    idx = SearchIndex()
    idx.url, idx.index = "http://os:9200", "docs"
    respx.head("http://os:9200/docs").mock(return_value=httpx.Response(404))
    create = respx.put("http://os:9200/docs").mock(return_value=httpx.Response(200, json={"acknowledged": True}))
    await idx.connect()
    assert idx.enabled and create.called and "mappings" in json.loads(create.calls[0].request.content)

    bulk = respx.post("http://os:9200/_bulk").mock(return_value=httpx.Response(200, json={"errors": False}))
    await idx.index_records([Record(title="Curcumin SLN", doi="10.1/x", key="doi:10.1/x", year=2020)])
    lines = bulk.calls[0].request.content.decode().strip().split("\n")
    assert json.loads(lines[0])["index"]["_id"] == "doi:10.1/x" and json.loads(lines[1])["year"] == 2020

    hit = {"_source": {"record": {"title": "Curcumin SLN"}}}
    respx.post("http://os:9200/docs/_search").mock(return_value=httpx.Response(200, json={
        "hits": {"total": {"value": 1}, "hits": [hit]}, "aggregations": {"anos": {"buckets": [{"key": 2020, "doc_count": 1}]}}}))
    res = await idx.search("curcumin")
    assert res["total"] == 1 and res["records"][0]["title"] == "Curcumin SLN" and res["aggregations"]["anos"][0]["key"] == 2020
