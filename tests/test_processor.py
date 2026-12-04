from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from PIL import Image, ImageChops

from prismspan.processor import Processor


@pytest.fixture
def proc(store, desktop):
    return Processor(store, lambda: desktop)


def test_lossless_native_tiles_and_offset(proc, desktop, tmp_path):
    im = Image.new("RGB",(32,24))
    im.putdata([(x+1,y+1,128) for y in range(24) for x in range(32)])
    path = tmp_path / "grid.png"
    im.save(path)
    assert proc.apply_wallpaper(path) == {"sharpness":"ultra", "native_ratio":1}
    assert desktop.pos == 4
    for key, rect in {"a":(0,4,20,16), "b":(20,0,32,24)}.items():
        with Image.open(desktop.paths[key]) as tile:
            assert tile.format == "PNG" and tile.size == im.crop(rect).size
            assert ImageChops.difference(tile, im.crop(rect)).getbbox() is None


def test_low_res_apply_no_black_edges(proc, desktop, tmp_path, make_image):
    path = tmp_path / "tiny.png"
    path.write_bytes(make_image((12,5),"red"))
    assert proc.apply_wallpaper(path,{"zoom":10,"offset_x":99,"offset_y":-99})["sharpness"]=="warning"
    for m in desktop.screens:
        with Image.open(desktop.paths[m.id]) as tile:
            assert tile.getextrema() == ((255,255),(0,0),(0,0))


def test_concurrent_apply_creates_five_independent_complete_generations(proc, desktop, store, tmp_path, make_image):
    path = tmp_path / "input.png"
    path.write_bytes(make_image())
    with ThreadPoolExecutor(5) as pool:
        result=list(pool.map(lambda _:proc.apply_wallpaper(path),range(5)))
    assert len(result)==5
    history=store.read()["history"]
    assert len(history)==5
    folders={Path(s["paths"]["a"]).parent for s in history[1:]} | {Path(desktop.paths["a"]).parent}
    assert len(folders)==5
    for folder in folders:
        assert len(list(folder.glob("*.png")))==2
        for n,m in enumerate(desktop.screens):
            with Image.open(folder/f"{n}.png") as img:
                assert img.size==m.size
                img.verify()


def test_undo_exact_paths_position_and_cleanup(proc, desktop, tmp_path, make_image):
    original = desktop.paths.copy()
    a, b = tmp_path/"a.png", tmp_path/"b.png"
    a.write_bytes(make_image(color="red")); b.write_bytes(make_image(color="blue"))
    proc.apply_wallpaper(a)
    a_paths = desktop.paths.copy()
    proc.apply_wallpaper(b)
    b_paths = desktop.paths.copy()
    proc.clear_unused_slices()
    assert all(Path(p).exists() for p in [*a_paths.values(),*b_paths.values()])
    proc.undo()
    assert desktop.paths==a_paths
    proc.undo()
    assert desktop.paths==original and desktop.pos==2
    proc.clear_unused_slices()
    assert not list(proc.slices.iterdir())
    with pytest.raises(ValueError):
        proc.undo()


def test_partial_com_failure_rolls_back_slices_history_and_position(proc, desktop, tmp_path, make_image, store):
    path = tmp_path/"image.png"
    path.write_bytes(make_image())
    original=desktop.paths.copy()
    desktop.fail_key="b"
    with pytest.raises(OSError):
        proc.apply_wallpaper(path)
    assert desktop.paths==original and desktop.pos==2
    assert not store.read()["history"] and not list(proc.slices.iterdir())


def test_missing_prior_file_or_changed_monitors_does_not_consume_undo(proc, desktop, tmp_path, make_image, store):
    path=tmp_path/"image.png"
    path.write_bytes(make_image())
    with pytest.raises(ValueError):
        proc.apply_wallpaper(path, expected=[])
    proc.apply_wallpaper(path)
    current=desktop.paths.copy()
    Path(store.read()["history"][0]["paths"]["a"]).unlink()
    with pytest.raises(ValueError):
        proc.undo()
    assert desktop.paths==current and len(store.read()["history"])==1


def test_failed_undo_compensates_and_can_retry(proc, desktop, tmp_path, make_image, store):
    path=tmp_path/"image.png"
    path.write_bytes(make_image())
    original=desktop.paths.copy()
    proc.apply_wallpaper(path)
    applied=desktop.paths.copy()
    desktop.fail_key="b"
    with pytest.raises(OSError):
        proc.undo()
    assert desktop.paths==applied and len(store.read()["history"])==1
    proc.undo()
    assert desktop.paths==original and not store.read()["history"]


def test_final_persistence_error_restores_original_desktop(proc, desktop, tmp_path, make_image, store, monkeypatch):
    path=tmp_path/"image.png"
    path.write_bytes(make_image())
    original=desktop.paths.copy()
    write=store._write
    def fail_metadata(data):
        if data["settings"].get("last_item")=="item":
            raise OSError("disk full")
        write(data)
    monkeypatch.setattr(store,"_write",fail_metadata)
    with pytest.raises(OSError):
        proc.apply_wallpaper(path,item_id="item")
    assert desktop.paths==original and desktop.pos==2
    assert not store.read()["history"] and not list(proc.slices.iterdir())


def test_spotlight_or_solid_color_snapshot_does_not_block_apply(proc, desktop, tmp_path, make_image, monkeypatch):
    path = tmp_path / "spotlight.png"
    path.write_bytes(make_image())
    monkeypatch.setattr(desktop, "wallpaper", lambda key: (_ for _ in ()).throw(OSError(0x80004005, "E_FAIL")))
    monkeypatch.setattr(desktop, "position", lambda: (_ for _ in ()).throw(OSError(0x80004005, "E_FAIL")))
    res = proc.apply_wallpaper(path)
    assert res["sharpness"] in ("ultra", "good", "warning")
    assert desktop.pos == 4 and all(Path(p).is_file() for p in desktop.paths.values())


def test_calibration_pattern_native_tiles_and_single_undo_entry(proc, desktop, store):
    original = desktop.paths.copy()
    assert proc.apply_calibration_pattern() == {"ok": True}
    first_paths = desktop.paths.copy()
    assert len(store.read()["history"]) == 1
    for m in desktop.screens:
        p = Path(first_paths[m.id])
        assert (p.parent / ".calibration").is_file()
        with Image.open(p) as tile:
            assert tile.size == m.size
    # Re-applying calibration pattern repeatedly must NOT pollute undo history
    assert proc.apply_calibration_pattern() == {"ok": True}
    assert len(store.read()["history"]) == 1
    proc.undo()
    assert desktop.paths == original and not store.read()["history"]
