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


def test_source_url_and_copy_link(app, client, make_image, monkeypatch):
    import prismspan.server as server_mod

    copied = []
    monkeypatch.setattr(server_mod, "copy_text_to_clipboard", copied.append)

    local_item = client("/api/import?name=local_only.png", make_image())
    assert local_item["source_url"] == ""
    with pytest.raises(HTTPError) as err:
        client("/api/copy_link", {"id": local_item["id"]})
    assert err.value.code == 400

    remote_item = app.library.register_remote(
        "85jxjo", "自然风光 · 85jxjo", 8192, 4608, "nature", "wallhaven",
        "https://w.wallhaven.cc/full/85/wallhaven-85jxjo.jpg",
        "https://th.wallhaven.cc/lg/85/85jxjo.jpg",
    )
    app.store.favorite(remote_item["id"], True, {})
    favs = client("/api/favorites")["items"]
    pub = next(i for i in favs if i["id"] == remote_item["id"])
    assert pub["source_url"] == "https://w.wallhaven.cc/full/85/wallhaven-85jxjo.jpg"
    res = client("/api/copy_link", {"id": remote_item["id"]})
    assert res == {"ok": True, "url": "https://w.wallhaven.cc/full/85/wallhaven-85jxjo.jpg"}
    assert copied == ["https://w.wallhaven.cc/full/85/wallhaven-85jxjo.jpg"]

    # Legacy wallhaven item without remote_url falls back to wallhaven page link
    legacy = app.library.ingest(make_image((48, 28)), "legacy_wh", category="nature", origin="wallhaven", remote="abc123")
    app.store.favorite(legacy["id"], True, {})
    pub_legacy = next(i for i in client("/api/favorites")["items"] if i["id"] == legacy["id"])
    assert pub_legacy["source_url"] == "https://wallhaven.cc/w/abc123"
    assert b"share-2" in client("/icons/share-2.svg")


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
