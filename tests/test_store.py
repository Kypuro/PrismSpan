from concurrent.futures import ThreadPoolExecutor
import json
import os

import pytest

from prismspan.store import Store, WEIGHTS, defaults


@pytest.mark.parametrize("bad", [b'{"version":', b'[]', b'null', b'\xff', b'{"items":[]}'])
def test_corrupt_backup_preserves_exact_bytes(tmp_path, bad):
    (tmp_path / "store.json").write_bytes(bad)
    state = Store(tmp_path)
    assert state.read() == defaults()
    assert next(tmp_path.glob("store.corrupt-*.json")).read_bytes() == bad
    assert Store(tmp_path).read() == defaults()


def test_failed_replace_preserves_memory_and_disk(store, monkeypatch):
    original = store.path.read_bytes()
    def fail(*_):
        raise OSError("disk full")
    monkeypatch.setattr("prismspan.store.os.replace", fail)
    with pytest.raises(OSError), store.edit() as s:
        s["settings"]["rotate"] = True
    assert store.read() == defaults()
    assert store.path.read_bytes() == original
    assert not list(store.root.glob("*.tmp"))


def test_invalid_nested_state_is_quarantined(tmp_path):
    s = defaults()
    s["weights"]["anime"] = "unknown"
    (tmp_path/"store.json").write_text(json.dumps(s),encoding="utf-8")
    assert Store(tmp_path).read()==defaults()
    assert len(list(tmp_path.glob("store.corrupt-*.json")))==1


def test_transient_windows_sharing_violation_retries(store, monkeypatch):
    replace=os.replace
    calls=[]
    def locked_once(a,b):
        calls.append(1)
        if len(calls)==1:
            error=PermissionError("temporarily locked")
            error.winerror=32
            raise error
        replace(a,b)
    monkeypatch.setattr("prismspan.store.os.replace",locked_once)
    with store.edit() as s:
        s["settings"]["rotate"]=True
    assert len(calls)==2 and Store(store.root).read()["settings"]["rotate"]


def test_favorites_non_destructive_taste_and_dismiss(store):
    with store.edit() as s:
        s["items"]["id"] = {"id":"id","category":"anime","path":"original.png","title":"example",
                            "origin":"local","width":30,"height":20}
    store.favorite("id", True, {"zoom":2})
    once = store.read()["weights"]["anime"]
    assert once > WEIGHTS["anime"]
    store.favorite("id", True, {"zoom":1.2})
    assert store.read()["weights"]["anime"] == once
    store.save_crop("id", {"offset_x":9, "zoom":9})
    assert Store(store.root).read()["favorites"]["id"] == {"offset_x":1,"offset_y":0,"zoom":3}
    assert store.read()["items"]["id"]["path"] == "original.png"
    store.dismiss("id")
    decreased = store.read()["weights"]["anime"]
    store.dismiss("id")
    assert decreased < once and store.read()["weights"]["anime"] == decreased
    assert Store(store.root).read()["dismissed"] == ["id"]
    store.favorite("id", False, {})
    assert not store.read()["favorites"]


def test_concurrent_edits_and_history_limit(store):
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(lambda n: store.push_history({"position":4,"paths":{"display":str(n)}}), range(20)))
    result = store.read()
    assert len(result["history"]) == 10
    assert len({x["paths"]["display"] for x in result["history"]}) == 10
    assert Store(store.root).read() == result


def test_applied_history_migration_dedup_and_remove(tmp_path):
    legacy = defaults()
    legacy.pop("applied")
    legacy["items"]["a"] = {"id":"a","category":"nature","path":"a.jpg","title":"A","origin":"wallhaven","width":4000,"height":2500}
    legacy["items"]["b"] = {"id":"b","category":"anime","path":"b.jpg","title":"B","origin":"wallhaven","width":4000,"height":2500}
    legacy["settings"]["last_item"] = "a"
    (tmp_path / "store.json").write_text(json.dumps(legacy), encoding="utf-8")

    st = Store(tmp_path)
    assert not list(tmp_path.glob("store.corrupt-*.json"))
    assert [e["id"] for e in st.read()["applied"]] == ["a"]

    st.record_applied("b", {"offset_x": 0.25, "zoom": 1.4}, applied_at=1000)
    st.record_applied("a", {"offset_y": -0.5, "zoom": 1.2}, applied_at=2000)
    applied = Store(tmp_path).read()["applied"]
    assert [e["id"] for e in applied] == ["a", "b"]
    assert applied[0]["crop"] == {"offset_x": 0.0, "offset_y": -0.5, "zoom": 1.2}
    assert applied[1]["applied_at"] == 1000

    st.remove_applied("a")
    assert [e["id"] for e in Store(tmp_path).read()["applied"]] == ["b"]
