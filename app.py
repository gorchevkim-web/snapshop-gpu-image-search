"""GPU Image Search Shop - search API (Step 10)."""
import io
import json
import os
import time
from pathlib import Path

import numpy as np
import torch
from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from PIL import Image, UnidentifiedImageError
from transformers import CLIPModel, CLIPProcessor

BASE = Path(__file__).resolve().parent
DATA = Path(os.getenv("SHOP_DATA_DIR", BASE / "data"))   # tests point this at a tiny fake catalog
MODEL_NAME = "openai/clip-vit-base-patch32"
MAX_UPLOAD_BYTES = 5 * 1024 * 1024   # 5 MB
MAX_IMAGE_SIDE = 6000                # pixels

# ---- Load the catalog (made on the Colab GPU in Steps 6-7) ----
meta = json.loads((DATA / "meta.json").read_text(encoding="utf-8"))
emb = np.load(DATA / "embeddings.npy").astype("float32")
if len(meta) != len(emb):
    raise RuntimeError("meta.json and embeddings.npy do not match")
index_by_id = {m["id"]: i for i, m in enumerate(meta)}

# ---- Load the AI model (uses a GPU automatically if the machine has one) ----
device = "cuda" if torch.cuda.is_available() else "cpu"
model = CLIPModel.from_pretrained(MODEL_NAME).to(device).eval()
processor = CLIPProcessor.from_pretrained(MODEL_NAME)

# ---- "Is this even a shop product?" check (zero-shot, uses CLIP's text side) ----
SHOP_LABELS = [
    "a shirt, t-shirt or top", "trousers, jeans or shorts", "a pair of shoes or sneakers",
    "sandals or flip flops", "a handbag or backpack", "a wallet", "a wrist watch",
    "sunglasses", "jewellery", "a belt", "socks or underwear", "a dress or saree",
    "a cap or hat", "a tie, scarf or stole", "a perfume bottle",
    "a makeup or skin care product",
]
OTHER_LABELS = [
    "a car or vehicle", "an animal or pet", "a landscape or nature scene",
    "food or a meal", "a building or a street", "a laptop, phone or other electronics",
    "furniture or a room", "a document, text or a screenshot", "a cartoon or drawing",
]
LABEL_TEXTS = (["a product photo of " + x for x in SHOP_LABELS]
               + ["a photo of " + x for x in OTHER_LABELS])
IS_OTHER = np.array([False] * len(SHOP_LABELS) + [True] * len(OTHER_LABELS))
LOGIT_SCALE = 100.0

# ---- Dials (can be changed with environment variables) ----
GOOD_SCORE = float(os.getenv("GOOD_SCORE", "0.80"))    # at or above: "good" match
WEAK_SCORE = float(os.getenv("WEAK_SCORE", "0.70"))    # at or above: "weak" match, below: "none"
OTHER_PROB = float(os.getenv("OTHER_PROB", "0.50"))    # "not a shop product" probability limit
SURE_SCORE = float(os.getenv("SURE_SCORE", "0.90"))    # a near-copy of a catalog photo is always trusted

app = FastAPI(title="GPU Image Search Shop API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)
app.mount("/images", StaticFiles(directory=DATA / "images"), name="images")


def product_view(i, score=None):
    item = dict(meta[i])
    item["imageUrl"] = f"/images/{meta[i]['id']}.jpg"
    if score is not None:
        item["score"] = round(float(score), 4)
    return item


def top_k(scores, k, exclude=None):
    scores = scores.copy()
    if exclude is not None:
        scores[exclude] = -1.0
    k = min(k, len(scores))
    idx = np.argpartition(-scores, k - 1)[:k]
    return idx[np.argsort(-scores[idx])]


def embed_image(img):
    inputs = processor(images=img, return_tensors="pt").to(device)
    with torch.no_grad():
        out = model.get_image_features(**inputs)
    if not torch.is_tensor(out):
        out = out.pooler_output
    v = out[0].float().cpu().numpy()
    return v / np.linalg.norm(v)


def embed_texts(prompts):
    inputs = processor(text=prompts, return_tensors="pt", padding=True).to(device)
    with torch.no_grad():
        out = model.get_text_features(**inputs)
    if not torch.is_tensor(out):
        out = out.pooler_output
    v = out.float().cpu().numpy()
    return v / np.linalg.norm(v, axis=1, keepdims=True)


label_emb = embed_texts(LABEL_TEXTS)


def other_probability(v):
    """Chance (0..1) that the photo shows something that is not a shop product."""
    logits = LOGIT_SCALE * (label_emb @ v)
    p = np.exp(logits - logits.max())
    p /= p.sum()
    return float(p[IS_OTHER].sum())


@app.get("/api/health")
def health():
    return {"status": "ok", "products": len(meta), "device": device}


@app.get("/api/categories")
def categories():
    counts = {}
    for m in meta:
        counts[m["subCategory"]] = counts.get(m["subCategory"], 0) + 1
    return [{"name": k, "count": v} for k, v in sorted(counts.items(), key=lambda kv: -kv[1])]


@app.get("/api/products")
def list_products(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    category: str | None = Query(None, max_length=50),
):
    idx = list(range(len(meta)))
    if category:
        c = category.lower()
        idx = [i for i in idx if meta[i]["subCategory"].lower() == c]
    page = idx[offset:offset + limit]
    return {"total": len(idx), "items": [product_view(i) for i in page]}


@app.get("/api/products/{product_id}")
def get_product(product_id: str):
    i = index_by_id.get(product_id)
    if i is None:
        raise HTTPException(404, "Product not found.")
    return product_view(i)


@app.get("/api/products/{product_id}/similar")
def similar(product_id: str, limit: int = Query(8, ge=1, le=24)):
    i = index_by_id.get(product_id)
    if i is None:
        raise HTTPException(404, "Product not found.")
    scores = emb @ emb[i]
    return {"results": [product_view(j, scores[j]) for j in top_k(scores, limit, exclude=i)]}


@app.post("/api/search/image")
def search_image(file: UploadFile = File(...), limit: int = Query(8, ge=1, le=24)):
    if not (file.content_type or "").startswith("image/"):
        raise HTTPException(400, "Please upload an image file (jpg, png or webp).")
    data = file.file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "The image is too big (maximum 5 MB).")
    try:
        img = Image.open(io.BytesIO(data))
        if max(img.size) > MAX_IMAGE_SIDE:
            raise HTTPException(400, "The image is too large (maximum 6000 pixels on a side).")
        img = img.convert("RGB")
    except HTTPException:
        raise
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise HTTPException(400, "This file is not a valid image.")

    t = time.perf_counter()
    v = embed_image(img)
    scores = emb @ v
    best = float(scores.max())
    p_other = other_probability(v)

    if p_other >= OTHER_PROB and best < SURE_SCORE:
        match, message = "none", ("This does not look like a shop product. "
                                  "Try a clear photo of clothing, shoes, a bag, a watch or an accessory.")
    elif best < WEAK_SCORE:
        match, message = "none", ("We don't have anything similar to this photo in our shop. "
                                  "If it is clothing, shoes, a bag, a watch or an accessory, "
                                  "try a clearer photo with the item in the middle.")
    elif best < GOOD_SCORE:
        match, message = "weak", "We are not sure. These are the closest products we have."
    else:
        match, message = "good", "Similar products found."

    results = []
    if match != "none":
        results = [product_view(j, scores[j]) for j in top_k(scores, limit)]
    took = (time.perf_counter() - t) * 1000
    return {
        "tookMs": round(took, 1),
        "device": device,
        "match": match,
        "message": message,
        "bestScore": round(best, 4),
        "otherProbability": round(p_other, 3),
        "results": results,
    }
