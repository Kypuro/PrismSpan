import io
import json
import socket
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

import pytest
from PIL import Image

from prismspan.sources import Library


def http(code):
    return HTTPError("https://wallhaven.cc", code, "test", {"Retry-After":"120"}, None)


@pytest.mark.parametrize("fault", [http(429), http(404), socket.timeout(), OSError("offline"),
                                   b"{bad", b'{"data":null}', b"[]"])
def test_network_faults_use_local_cache(store, make_image, fault):
    calls = []
    def request(url, limit):
        calls.append(url)
        if isinstance(fault, Exception):
            raise fault
        return fault
    lib = Library(store, request=request)
    item = lib.ingest(make_image(), "local")
    daily = lib.daily((32,24))
    assert [i["id"] for i in daily["items"]] == [item["id"]]
    assert daily["notice"]
    assert lib.daily((32,24))["items"] == daily["items"]
    assert len(calls) >= 1
    if isinstance(fault, HTTPError) and fault.code == 429:
        before_wh = sum("wallhaven.cc" in u for u in calls)
        lib.refresh_daily((32,24))
        assert sum("wallhaven.cc" in u for u in calls) == before_wh


def test_api_gate_actual_dimensions_corruption_and_query(store, make_image):
    queries = []
    urls = []
    def row(key, size=40):
        return {"id":key,"path":"https://w.wallhaven.cc/full/"+key, "dimension_x":size,"dimension_y":size}
    def request(url, limit):
        if "wallhaven.cc/api/v1/search?" in url:
            queries.append(parse_qs(urlsplit(url).query))
            return json.dumps({"data":[row("metadata-small",10), row("corrupt"),row("404"),row("actual-small"),row("valid")]}).encode()
        if "wikimedia.org" in url or "nasa.gov" in url:
            return b"{}"
        key = url.rsplit("/",1)[1]
        urls.append(key)
        if key == "404":
            raise http(404)
        if key == "corrupt":
            return b"not image data"
        return make_image((40,40) if key=="valid" else (20,20))
    lib = Library(store, request=request)
    daily = lib.daily((32,24))
    titles = {i["title"].split(" · ")[-1]: i for i in daily["items"]}
    assert "metadata-small" not in titles
    assert "valid" in titles
    assert all(q["atleast"]==["32x24"] and q["purity"]==["100"] for q in queries)
    assert lib.materialize(titles["valid"]["id"], (32,24)).is_file()
    for bad in ("corrupt", "404", "actual-small"):
        with pytest.raises(Exception):
            lib.materialize(titles[bad]["id"], (32,24))
    assert any(q["categories"]==["010"] for q in queries)
    assert len(list(lib.raw.iterdir())) == 1


def test_refresh_nonduplicate_offline_seed_and_dismiss(store, tmp_path, make_image):
    seed = tmp_path / "seed"
    seed.mkdir()
    for n in range(18):
        (seed / f"nature_{n}.png").write_bytes(make_image(color=(n,20,40)))
    (seed / "small.png").write_bytes(make_image((10,10)))
    def offline(*_):
        raise OSError("offline")
    lib = Library(store, seed, request=offline)
    first = lib.daily((32,24))["items"]
    assert len(first)==8 and all(i["width"]>=32 for i in first)
    assert lib.daily((32,24))["items"] == first
    second = lib.refresh_daily((32,24))["items"]
    assert len(second)==8 and not ({i["id"] for i in first} & {i["id"] for i in second})
    hidden = second[0]["id"]
    store.dismiss(hidden)
    assert hidden not in [i["id"] for i in lib.daily((32,24))["items"]]
    assert not lib.daily((100,100))["items"]


def test_local_import_duplicate_exif_previews_and_missing_favorite(store):
    img = Image.new("RGB",(30,50),"red")
    exif = Image.Exif()
    exif[274] = 6
    data = io.BytesIO()
    img.save(data, "JPEG", exif=exif)
    lib = Library(store)
    item = lib.ingest(data.getvalue(), "Local")
    assert (item["width"],item["height"]) == (50,30)
    assert item["id"] == lib.ingest(data.getvalue(),"again")["id"]
    assert len(lib.listing("local")) == 1
    with Image.open(lib.preview(item["id"], False)) as preview:
        assert preview.size == (50,30)
    store.favorite(item["id"],True,{})
    Path(item["path"]).unlink()
    assert lib.listing("favorites")[0]["available"] is False
    with pytest.raises(FileNotFoundError):
        lib.preview(item["id"], True)


def test_cleanup_keeps_pinned_sources_and_promoted_local_imports(store, make_image):
    lib = Library(store)
    generated = [lib.ingest(make_image(color=(i,0,0)),str(i),"nature","wallhaven",str(i)) for i in range(4)]
    store.favorite(generated[0]["id"],True,{})
    with store.edit() as s:
        s["daily"]["ids"] = [generated[1]["id"]]
    local = lib.ingest(make_image(color=(2,0,0)),"my import")
    assert local["origin"] == "local"
    lib.preview(local["id"], True)
    lib.clear_cache()
    assert all(Path(i["path"]).exists() for i in generated[:3])
    assert not Path(generated[3]["path"]).exists()
    assert not list(lib.previews.iterdir())


def test_cancel_prefetches_and_wallhaven_prefers_compact_highres(store, make_image):
    import threading
    from prismspan.sources import DownloadCancelled, fetch

    ev = threading.Event()
    ev.set()
    with pytest.raises(DownloadCancelled):
        fetch("https://example.invalid/x.jpg", 1024, cancel_event=ev)

    def request(url, limit):
        if "wallhaven.cc/api/v1/search?" in url:
            return json.dumps({"data": [
                {"id": "huge", "path": "https://w.wallhaven.cc/full/huge.png", "dimension_x": 6000, "dimension_y": 3375, "file_size": 15_000_000},
                {"id": "fast", "path": "https://w.wallhaven.cc/full/fast.jpg", "dimension_x": 6000, "dimension_y": 3375, "file_size": 2_400_000},
            ]}).encode()
        return b"{}"

    lib = Library(store, request=request)
    seen = set()
    added, err = lib._fetch_wallhaven("nature", (32, 24), 1, seen, set(), 1e18)
    assert added == 1 and not err
    items = list(store.read()["items"].values())
    assert len(items) == 1 and items[0]["remote"] == "fast" and items[0]["file_size"] == 2_400_000


def test_category_search_uses_seed_and_stays_infinite_and_transient_error_allows_retry(store):
    urls = []

    def request(url, limit):
        urls.append(url)
        if "wallhaven.cc/api/v1/search?" in url:
            return json.dumps({
                "meta": {"last_page": 1},
                "data": [
                    {"id": "an1", "path": "https://w.wallhaven.cc/full/an1.jpg", "dimension_x": 5120, "dimension_y": 2880},
                ],
            }).encode()
        return b"{}"

    lib = Library(store, request=request)
    res = lib.search("", (3580, 1616), category="anime", page=2)
    wh_urls = [u for u in urls if "wallhaven.cc/api/v1/search?" in u]
    assert wh_urls and "sorting=random" in wh_urls[0] and "seed=" in wh_urls[0]
    # Even when Wallhaven reports last_page=1 for a sub-keyword, category browsing stays infinite (has_more=True)
    # and falls back to broad category query when <12 items are returned.
    assert res["has_more"] is True
    assert len(wh_urls) >= 2 and "q=" not in wh_urls[-1]

    # Keyword search on transient error must keep has_more=True so UI never permanently locks out retry.
    err_lib = Library(store, request=lambda *_: (_ for _ in ()).throw(OSError("timeout")))
    err_res = err_lib.search("aurora", (3580, 1616), page=2)
    assert err_res["has_more"] is True and err_res["notice"]


def test_discover_deprioritizes_recently_seen_and_varies_queries(store):
    batch_no = [0]
    seen_queries = []

    def request(url, limit):
        if "wallhaven.cc/api/v1/search?" in url:
            q = parse_qs(urlsplit(url).query).get("q", [""])[0]
            if q:
                seen_queries.append(q)
            batch_no[0] += 1
            n = batch_no[0]
            # Always include 10 repeated IDs ("dup0".."dup9") plus 10 brand-new IDs per call
            rows = [
                {"id": f"dup{i}", "path": f"https://w.wallhaven.cc/full/dup{i}.jpg", "dimension_x": 5120, "dimension_y": 2880}
                for i in range(10)
            ] + [
                {"id": f"new{n}_{i}", "path": f"https://w.wallhaven.cc/full/new{n}_{i}.jpg", "dimension_x": 5120, "dimension_y": 2880}
                for i in range(10)
            ]
            return json.dumps({"meta": {"last_page": 5}, "data": rows}).encode()
        return b"{}"

    lib = Library(store, request=request)
    first = lib.search("", (3580, 1616), category="nature", page=1)
    first_ids = {i["id"] for i in first["items"]}
    second = lib.search("", (3580, 1616), category="nature", page=1)
    second_ids = {i["id"] for i in second["items"]}
    # Second entry into the same category must pick a different sub-query and avoid repeating first-visit items!
    assert len(set(seen_queries)) >= 2
    assert not (first_ids & second_ids)


def test_mpo_jpeg_is_accepted_as_jpg(store, make_image):
    from prismspan.sources import FORMATS, inspect_image

    assert FORMATS["MPO"] == ".jpg"
    # Concatenate two JPEG images with MPF marker (APP2 "MPF\0") so Pillow identifies format as MPO.
    jpg = make_image((64, 40), color="teal", fmt="JPEG")
    mpf_payload = b"MPF\x00MM\x00\x2a\x00\x00\x00\x08\x00\x01\xb0\x00\x00\x07\x00\x00\x00\x040100\x00\x00\x00\x00"
    app2 = b"\xff\xe2" + (len(mpf_payload) + 2).to_bytes(2, "big") + mpf_payload
    mpo = jpg[:2] + app2 + jpg[2:] + jpg
    size, ext = inspect_image(io.BytesIO(mpo), decode=True)
    assert size == (64, 40) and ext == ".jpg"
