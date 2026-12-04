import json
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from prismspan.main import rotation_check
from prismspan.server import App, start_server


@pytest.fixture
def app(tmp_path, desktop):
    a = App(tmp_path/"app", desktop=lambda: desktop)
    a.library.request = lambda *_: (_ for _ in ()).throw(OSError("offline"))
    return a


@pytest.fixture
def client(app):
    server, url = start_server(app)
    def call(route, data=None, headers=None):
        body = data if isinstance(data,bytes) else json.dumps(data).encode() if data is not None else None
        req = Request(url+route, data=body, headers=headers if headers is not None else {"X-PrismSpan":"1"})
        with urlopen(req,timeout=5) as r:
            payload = r.read()
            return json.loads(payload) if "application/json" in r.headers["Content-Type"] else payload
    try:
        yield call
    finally:
        server.shutdown()
        server.server_close()


def test_full_api_workflow(client, desktop, make_image):
    top = client("/api/topology")
    assert top["width"]==32 and top["top"]==-4
    assert b"PrismSpan" in client("/")
    data=make_image()
    item=client("/api/import?name=local.png",data)
    key=item["id"]
    assert client("/api/original/"+key)==data
    assert client("/api/thumbnail/"+key)[:2]==b"\xff\xd8"
    assert client("/api/image/"+key)[:2]==b"\xff\xd8"
    assert client("/api/local")["items"][0]["id"]==key
    assert client("/api/daily")["items"][0]["id"]==key
    client("/api/favorite",{"id":key,"enabled":True})
    client("/api/crop",{"id":key,"crop":{"offset_x":.4,"zoom":1.8}})
    assert client("/api/favorites")["items"][0]["crop"]["zoom"]==1.8
    assert client("/api/progress/"+key)["stage"]=="idle"
    original=desktop.paths.copy()
    assert client("/api/calibration_pattern",{})=={"ok":True}
    client("/api/undo",{})
    assert desktop.paths==original
    client("/api/apply",{"id":key,"monitors":top["monitors"]})
    assert desktop.paths!=original and client("/api/settings")["canUndo"]
    client("/api/undo",{})
    assert desktop.paths==original and not client("/api/settings")["canUndo"]
    client("/api/cleanup",{})
    assert client("/api/original/"+key)==data
    assert client("/api/refresh",{})["items"]
    client("/api/dismiss",{"id":key})
    assert not client("/api/daily")["items"]


@pytest.mark.parametrize("headers",[{},{"X-PrismSpan":"1","Origin":"https://elsewhere.invalid"},
                                    {"X-PrismSpan":"1","Host":"elsewhere.invalid"}])
def test_cross_origin_write_refused(client,headers):
    with pytest.raises(HTTPError) as err:
        client("/api/undo",{},headers)
    assert err.value.code==403


def test_reject_upload_and_invalid_weights_without_partial_updates(client):
    for route,body in [("/api/import",b"not an image"),
                       ("/api/settings",{"rotate":True,"weights":{"nature":0,"anime":0,"pattern":0}})]:
        with pytest.raises(HTTPError) as err:
            client(route,body)
        assert err.value.code==400
    assert not client("/api/settings")["rotate"]


def test_startup_opt_in_and_daily_rotation_once(app, monkeypatch, make_image):
    changes=[]
    monkeypatch.setattr("prismspan.server.windows_startup",changes.append)
    rotation_check(app)
    assert not changes and not app.store.read()["history"]
    i=app.library.ingest(make_image(),"item")
    app.store.favorite(i["id"],True,{"zoom":2})
    app.update_settings({"rotate":True,"startup":True,"source":"favorites"})
    rotation_check(app)
    rotation_check(app)
    assert changes==[True] and len(app.store.read()["history"])==1
