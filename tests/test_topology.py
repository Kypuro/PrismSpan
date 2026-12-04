from itertools import product

import pytest

from prismspan.topology import Monitor, bounds, compute_viewport_crops


ASYM = [Monitor("L", 0, 0, 2560, 1440), Monitor("P", 2560, -538, 4000, 2022)]
LEFT = [Monitor("P", -1440, -690, 0, 1870), Monitor("L", 0, 0, 2560, 1440)]
SINGLE = [Monitor("S", -800, -700, 1120, 380)]
TRIPLE = [*ASYM, Monitor("upper", 0, -1440, 2560, 0)]


def test_negative_y_exact_native_crops():
    assert bounds(ASYM) == (0, -538, 4000, 2022)
    result = compute_viewport_crops(4000, 2560, ASYM)
    assert result["crops"] == {"L": (0,538,2560,1978), "P": (2560,0,4000,2560)}
    assert result["sharpness"] == "ultra"


@pytest.mark.parametrize("monitors", [ASYM, LEFT, SINGLE, TRIPLE])
@pytest.mark.parametrize("size", [(6000,4000), (1920,1080), (50,500), (3000,125)])
def test_extreme_pan_zoom_never_samples_outside_source(monitors, size):
    for x, y, z in product([-99, 99], [-99, 99], [.1, 10]):
        result = compute_viewport_crops(*size, monitors, x, y, z)
        assert result == compute_viewport_crops(*size, monitors, x/99, y/99, max(1,min(z,3)))
        for m in monitors:
            l,t,r,b = result["crops"][m.id]
            assert 0 <= l < r <= size[0] and 0 <= t < b <= size[1]
            assert (r-l)/(b-t) == pytest.approx(m.size[0]/m.size[1])


def test_pan_direction_and_native_ratio():
    m = [Monitor("m",0,0,100,100)]
    assert compute_viewport_crops(200,100,m,1)["crops"]["m"] == (0,0,100,100)
    assert compute_viewport_crops(200,100,m,-1)["crops"]["m"] == (100,0,200,100)
    assert compute_viewport_crops(1920,1080,ASYM)["sharpness"] == "warning"
    for size, level in [(100,"ultra"),(99,"good"),(85,"good"),(84,"warning")]:
        assert compute_viewport_crops(size,size,m)["sharpness"] == level


def test_invalid_geometry():
    for args in [(0,10,SINGLE), (10,10,[]), (10,10,[Monitor("bad",0,0,0,5)]), (10,10,SINGLE,float("nan"))]:
        with pytest.raises(ValueError):
            compute_viewport_crops(*args)


def test_disconnected_com_monitor_is_not_a_viewport(monkeypatch):
    from prismspan.topology import Desktop
    d=Desktop()
    monkeypatch.setattr(d,"_string",lambda index,types,n:("live","disconnected")[n])
    def call(index,types,*args):
        if index==6:
            args[0]._obj.value=2
        elif args[0]=="disconnected":
            raise OSError(0x80004005,"No active RECT")
        else:
            rect=args[1]._obj
            rect.left,rect.top,rect.right,rect.bottom=-50,0,0,80
        return 0
    monkeypatch.setattr(d,"_call",call)
    assert d.monitors()==[Monitor("live",-50,0,0,80)]


def test_dpi_preference_and_fallback(monkeypatch):
    from types import SimpleNamespace
    from prismspan import topology as t
    calls = []
    def user(success):
        return SimpleNamespace(SetProcessDpiAwarenessContext=lambda ctx: calls.append(ctx.value) or success)
    monkeypatch.setattr(t.C, "WinDLL", lambda *a, **k: user(True), raising=False)
    monkeypatch.setattr(t.C, "windll", SimpleNamespace(shcore=SimpleNamespace(
        SetProcessDpiAwareness=lambda v: calls.append(v))), raising=False)
    t.enable_physical_pixels()
    assert calls == [t.C.c_void_p(-4).value]
    monkeypatch.setattr(t.C, "WinDLL", lambda *a, **k: user(False))
    t.enable_physical_pixels()
    assert calls[-1] == 2


def test_apply_monitor_offsets_and_clamping():
    from prismspan.topology import Monitor, apply_monitor_offsets, clean_offsets

    m0 = Monitor("left", 0, 0, 2560, 1440)
    m1 = Monitor("right", 2560, -538, 4000, 2022)
    cleaned = clean_offsets({"right": {"dx": 9999, "dy": -9999}, "left": {"dx": 0, "dy": 0}})
    assert cleaned == {"right": {"dx": 800, "dy": -800}}
    shifted = apply_monitor_offsets([m0, m1], {"right": {"dx": 30, "dy": -24}})
    assert shifted[0] == m0
    assert shifted[1] == Monitor("right", 2590, -562, 4030, 1998)


def test_normalize_physical_layout_mixed_ppi():
    from prismspan.topology import Monitor, compute_viewport_crops, normalize_physical_layout

    # Kypuro setup: 24" 2560x1440 (122.5 PPI) left + 15.4" 1600x2560 portrait (196.0 PPI) right
    sac = Monitor("sac", 0, 0, 2560, 1440)
    boe = Monitor("boe", 2560, -252, 4160, 2308)
    norm, _ = normalize_physical_layout([boe, sac], {"sac": 122.5, "boe": 196.0})
    norm_by_id = {m.id: m for m in norm}
    assert norm_by_id["sac"] == sac
    assert norm_by_id["boe"].size == (1000, 1600)
    assert norm_by_id["boe"].left == norm_by_id["sac"].right  # Zero-gap bezel seam
    plan = compute_viewport_crops(6000, 4000, norm, native_sizes={"sac": sac.size, "boe": boe.size})
    assert plan["native_ratio"] >= 1.0 and plan["sharpness"] == "ultra"

    # Matched PPI monitors stay unchanged
    same, _ = normalize_physical_layout([sac, boe], {"sac": 109.0, "boe": 109.0})
    assert same == [sac, boe]

    # Top-aligned and bottom-aligned mixed-PPI monitors stay exact after PPI scaling
    boe_top = Monitor("boe", 2560, 0, 4160, 2560)
    norm_top, _ = normalize_physical_layout([boe_top, sac], {"sac": 122.5, "boe": 196.0})
    assert {m.id: m for m in norm_top}["boe"].top == 0
    boe_bot = Monitor("boe", 2560, -1120, 4160, 1440)
    norm_bot, _ = normalize_physical_layout([boe_bot, sac], {"sac": 122.5, "boe": 196.0})
    assert {m.id: m for m in norm_bot}["boe"].bottom == 1440


def test_effective_offsets_space_migration():
    from prismspan.topology import effective_offsets

    legacy = {"offsets": {"m1": {"dx": 0, "dy": 184}}}
    # Pre-PPI raw offsets are ignored once mixed-PPI scaling is active, but kept on matched-PPI setups
    assert effective_offsets(legacy, ppi_scaled=True) == {}
    assert effective_offsets(legacy, ppi_scaled=False) == {"m1": {"dx": 0, "dy": 184}}
    # Explicit offsets_space must match current mode
    ppi_saved = {"offsets": {"m1": {"dx": 12, "dy": -8}}, "offsets_space": "ppi"}
    assert effective_offsets(ppi_saved, ppi_scaled=True) == {"m1": {"dx": 12, "dy": -8}}
    assert effective_offsets(ppi_saved, ppi_scaled=False) == {}
