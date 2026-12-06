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
    assert not client("/api/applied")["items"]
    client("/api/undo",{})
    assert desktop.paths==original
    client("/api/apply",{"id":key,"crop":{"offset_x":.2,"zoom":1.3},"monitors":top["monitors"]})
    assert desktop.paths!=original and client("/api/settings")["canUndo"]
    applied_items = client("/api/applied")["items"]
    assert len(applied_items) == 1 and applied_items[0]["id"] == key and applied_items[0]["applied_at"] > 0
    client("/api/undo",{})
    assert desktop.paths==original and not client("/api/settings")["canUndo"]
    client("/api/cleanup",{})
    assert client("/api/original/"+key)==data
    assert client("/api/remove_applied",{"id":key})=={"ok":True}
    assert not client("/api/applied")["items"]
    assert client("/api/refresh",{})["items"]
    client("/api/dismiss",{"id":key})
    assert not client("/api/daily")["items"]


def test_applied_history_preserves_online_raw_on_cleanup(app, client, make_image):
    top = client("/api/topology")
    raw_bytes = make_image()
    item = app.library.ingest(raw_bytes, "remote_keep", category="nature", origin="wallhaven", remote="abc123")
    key = item["id"]
    client("/api/apply", {"id": key, "crop": {"offset_x": -0.3, "zoom": 1.25}, "monitors": top["monitors"]})
    # Even without favoriting and even after daily changes, cleanup must retain applied raw file.
    with app.store.edit() as s:
        s["daily"] = {}
        s["settings"]["last_item"] = "other"
    client("/api/cleanup", {})
    applied = client("/api/applied")["items"]
    assert len(applied) == 1 and applied[0]["id"] == key and applied[0]["available"]
    assert applied[0]["crop"]["zoom"] == 1.25
    assert client("/api/original/" + key) == raw_bytes
    # Rotation with source='applied' works
    assert client("/api/settings", {"source": "applied"})["source"] == "applied"
    assert app.rotate("applied") == "remote_keep"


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


def test_csp_allows_all_remote_thumbnail_hosts(app):
    server, url = start_server(app)
    try:
        with urlopen(Request(url + "/"), timeout=5) as r:
            csp = r.headers.get("Content-Security-Policy", "")
        for host in ("https://th.wallhaven.cc", "https://w.wallhaven.cc",
                     "https://upload.wikimedia.org", "https://thumb.wikimedia.org",
                     "https://images-assets.nasa.gov"):
            assert host in csp
    finally:
        server.shutdown()
        server.server_close()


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
