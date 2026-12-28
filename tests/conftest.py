"""Test setup: a tiny fake catalog and a fake AI model.

The tests do not download the real CLIP model or need the real data, so they run in seconds
on any machine. They test the API rules (paging, validation, match levels, safety checks).
"""
import contextlib
import json
import os
import sys
import tempfile
import types
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
N, DIM = 200, 512
CATEGORIES = ["Shoes", "Bags", "Watches", "Topwear"]


class Vec:
    def __init__(self, a):
        self.a = a

    def float(self):
        return self

    def cpu(self):
        return self

    def numpy(self):
        return self.a


class Inputs(dict):
    def to(self, device):
        return self


@pytest.fixture(scope="session")
def shop():
    """Builds the fake catalog, installs the fake AI model, and loads the real app.py."""
    data = Path(tempfile.mkdtemp()) / "data"
    (data / "images").mkdir(parents=True)
    rng = np.random.default_rng(0)
    emb = rng.standard_normal((N, DIM)).astype("float32")
    emb /= np.linalg.norm(emb, axis=1, keepdims=True)
    meta = [
        {"id": str(1000 + i), "masterCategory": "Test", "subCategory": CATEGORIES[i % 4], "gender": "Men"}
        for i in range(N)
    ]
    for m in meta[:3]:
        Image.new("RGB", (32, 32), (200, 10, 10)).save(data / "images" / f"{m['id']}.jpg")
    np.save(data / "embeddings.npy", emb)
    (data / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    os.environ["SHOP_DATA_DIR"] = str(data)

    state = {"vector": emb[1].copy()}      # what the fake AI returns for the next photo
    text_rng = np.random.default_rng(7)

    class ImageOut:
        def __getitem__(self, i):
            return Vec(state["vector"])

    torch = types.ModuleType("torch")
    torch.cuda = types.SimpleNamespace(is_available=lambda: False)
    torch.no_grad = lambda: contextlib.nullcontext()
    torch.is_tensor = lambda x: True

    class FakeModel:
        @classmethod
        def from_pretrained(cls, name):
            return cls()

        def to(self, device):
            return self

        def eval(self):
            return self

        def get_image_features(self, **kw):
            return ImageOut()

        def get_text_features(self, **kw):
            return Vec(text_rng.standard_normal((kw["n"], DIM)).astype("float32"))

    class FakeProcessor:
        @classmethod
        def from_pretrained(cls, name):
            return cls()

        def __call__(self, images=None, text=None, return_tensors=None, padding=None):
            out = Inputs(x=1)
            if text is not None:
                out["n"] = len(text)
            return out

    transformers = types.ModuleType("transformers")
    transformers.CLIPModel = FakeModel
    transformers.CLIPProcessor = FakeProcessor

    saved = {k: sys.modules.get(k) for k in ("torch", "transformers", "app")}
    sys.modules["torch"] = torch
    sys.modules["transformers"] = transformers
    sys.modules.pop("app", None)
    sys.path.insert(0, str(ROOT))
    import app as app_module
    from fastapi.testclient import TestClient

    yield types.SimpleNamespace(app=app_module, client=TestClient(app_module.app), emb=emb, meta=meta, state=state)

    sys.path.remove(str(ROOT))
    for k, v in saved.items():
        if v is None:
            sys.modules.pop(k, None)
        else:
            sys.modules[k] = v
