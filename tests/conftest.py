import io
from pathlib import Path

import pytest
from PIL import Image

from prismspan.store import Store
from prismspan.topology import Desktop, Monitor


@pytest.fixture(autouse=True)
def protect_real_desktop(monkeypatch):
    def forbidden(*_):
        pytest.fail("A test attempted to modify the real Windows desktop")
    monkeypatch.setattr(Desktop, "set_wallpaper", forbidden)
    monkeypatch.setattr(Desktop, "set_position", forbidden)


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path / "data")


@pytest.fixture
def make_image():
    def make(size=(48, 36), color="teal", fmt="PNG"):
        out = io.BytesIO()
        Image.new("RGB", size, color).save(out, fmt)
        return out.getvalue()
    return make


class FakeDesktop:
    def __init__(self, root):
        self.screens = [Monitor("a", 0, 0, 20, 12), Monitor("b", 20, -4, 32, 20)]
        original = root / "original.png"
        Image.new("RGB", (4, 4), "gold").save(original)
        self.paths = {m.id: str(original) for m in self.screens}
        self.pos = 2
        self.fail_key = None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass

    def monitors(self):
        return self.screens

    def wallpaper(self, key):
        return self.paths[key]

    def set_wallpaper(self, key, path):
        if self.fail_key == key:
            self.fail_key = None
            raise OSError("disconnected")
        assert not path or Path(path).exists()
        self.paths[key] = path

    def position(self):
        return self.pos

    def set_position(self, value):
        self.pos = value


@pytest.fixture
def desktop(tmp_path):
    return FakeDesktop(tmp_path)
