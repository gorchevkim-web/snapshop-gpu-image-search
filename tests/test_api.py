import io

import numpy as np
from PIL import Image


def png(size=(64, 64), fmt="PNG"):
    buf = io.BytesIO()
    Image.new("RGB", size, (10, 200, 10)).save(buf, fmt)
    return buf.getvalue()


def unit(v):
    return (v / np.linalg.norm(v)).astype("float32")


def search(shop, vector, query=""):
    shop.state["vector"] = unit(vector)
    r = shop.client.post(f"/api/search/image{query}", files={"file": ("x.png", png(), "image/png")})
    return r


# ---------- catalog endpoints ----------

def test_health(shop):
    j = shop.client.get("/api/health").json()
    assert j == {"status": "ok", "products": 200, "device": "cpu"}


def test_list_products_default_and_paging(shop):
    j = shop.client.get("/api/products").json()
    assert j["total"] == 200 and len(j["items"]) == 20
    assert j["items"][0]["imageUrl"] == "/images/1000.jpg"
    page2 = shop.client.get("/api/products?limit=5&offset=5").json()["items"]
    assert [p["id"] for p in page2] == ["1005", "1006", "1007", "1008", "1009"]


def test_paging_limits_are_validated(shop):
    for q in ("limit=0", "limit=101", "offset=-1"):
        assert shop.client.get(f"/api/products?{q}").status_code == 422


def test_category_filter_is_case_insensitive(shop):
    j = shop.client.get("/api/products?category=bags&limit=100").json()
    assert j["total"] == 50 and all(p["subCategory"] == "Bags" for p in j["items"])
    assert shop.client.get("/api/products?category=nope").json() == {"total": 0, "items": []}


def test_offset_past_the_end_is_empty(shop):
    j = shop.client.get("/api/products?offset=99999").json()
    assert j["items"] == [] and j["total"] == 200


def test_categories_add_up(shop):
    j = shop.client.get("/api/categories").json()
    assert sum(c["count"] for c in j) == 200 and len(j) == 4


def test_get_product_and_404(shop):
    assert shop.client.get("/api/products/1001").json()["subCategory"] == "Bags"
    assert shop.client.get("/api/products/does-not-exist").status_code == 404


def test_similar_is_sorted_and_excludes_itself(shop):
    j = shop.client.get("/api/products/1001/similar?limit=6").json()["results"]
    assert len(j) == 6 and all(p["id"] != "1001" for p in j)
    scores = [p["score"] for p in j]
    assert scores == sorted(scores, reverse=True)
    assert shop.client.get("/api/products/nope/similar").status_code == 404


def test_images_are_served_and_folder_escape_is_blocked(shop):
    r = shop.client.get("/images/1001.jpg")
    assert r.status_code == 200 and r.headers["content-type"] == "image/jpeg"
    for path in ("/images/../app.py", "/images/%2e%2e/app.py"):
        r = shop.client.get(path)
        assert r.status_code in (400, 404) and b"CLIPModel" not in r.content


def test_cors_allows_only_the_dev_site(shop):
    ok = shop.client.options("/api/products", headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET"})
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:5173"
    bad = shop.client.options("/api/products", headers={"Origin": "http://evil.example", "Access-Control-Request-Method": "GET"})
    assert "access-control-allow-origin" not in bad.headers


# ---------- photo search: input checks ----------

def test_search_rejects_bad_uploads(shop):
    c = shop.client
    assert c.post("/api/search/image", files={"file": ("x.txt", b"hello", "text/plain")}).status_code == 400
    assert c.post("/api/search/image", files={"file": ("x.png", b"not an image", "image/png")}).status_code == 400
    assert c.post("/api/search/image", files={"file": ("big.png", b"\0" * (5 * 1024 * 1024 + 10), "image/png")}).status_code == 413
    assert c.post("/api/search/image", files={"file": ("wide.png", png((6001, 2)), "image/png")}).status_code == 400
    assert c.post("/api/search/image").status_code == 422


def test_search_accepts_jpeg_and_png(shop):
    shop.state["vector"] = shop.emb[1].copy()
    for fmt, ctype in (("PNG", "image/png"), ("JPEG", "image/jpeg")):
        r = shop.client.post("/api/search/image", files={"file": ("x", png(fmt=fmt), ctype)})
        assert r.status_code == 200


def test_search_limit_is_validated(shop):
    assert search(shop, shop.emb[1], "?limit=3").json()["results"].__len__() == 3
    assert search(shop, shop.emb[1], "?limit=25").status_code == 422


# ---------- photo search: match levels and the "not a shop product" check ----------

def test_near_copy_of_a_catalog_photo_is_a_good_match(shop):
    noise = 0.01 * np.random.default_rng(1).standard_normal(512)
    j = search(shop, shop.emb[1] + noise).json()
    assert j["match"] == "good" and j["bestScore"] > 0.95
    assert len(j["results"]) == 8 and j["results"][0]["id"] == "1001"
    assert {"message", "bestScore", "otherProbability", "tookMs", "device"} <= set(j)


def test_score_decides_good_weak_or_none(shop, monkeypatch):
    app = shop.app
    v = unit(np.random.default_rng(5).standard_normal(512))
    best = float((shop.emb @ v).max())
    monkeypatch.setattr(app, "OTHER_PROB", 1.1)          # switch the "not a product" check off here

    monkeypatch.setattr(app, "GOOD_SCORE", best - 0.01); monkeypatch.setattr(app, "WEAK_SCORE", best - 0.02)
    j = search(shop, v).json(); assert j["match"] == "good" and len(j["results"]) == 8

    monkeypatch.setattr(app, "GOOD_SCORE", best + 0.01); monkeypatch.setattr(app, "WEAK_SCORE", best - 0.01)
    j = search(shop, v).json(); assert j["match"] == "weak" and len(j["results"]) == 8

    monkeypatch.setattr(app, "GOOD_SCORE", best + 0.02); monkeypatch.setattr(app, "WEAK_SCORE", best + 0.01)
    j = search(shop, v).json()
    assert j["match"] == "none" and j["results"] == [] and "similar" in j["message"]
    assert abs(j["bestScore"] - round(best, 4)) < 1e-4


def test_photo_of_something_else_is_rejected(shop, monkeypatch):
    app = shop.app
    monkeypatch.setattr(app, "SURE_SCORE", 0.90)
    other = int(np.where(app.IS_OTHER)[0][0])
    j = search(shop, app.label_emb[other]).json()
    assert j["match"] == "none" and j["results"] == []
    assert j["otherProbability"] > 0.9 and "shop product" in j["message"]


def test_shop_like_photo_passes_the_check(shop, monkeypatch):
    app = shop.app
    monkeypatch.setattr(app, "WEAK_SCORE", -1.0); monkeypatch.setattr(app, "GOOD_SCORE", -0.5)
    shop_label = int(np.where(~app.IS_OTHER)[0][0])
    j = search(shop, app.label_emb[shop_label]).json()
    assert j["otherProbability"] < 0.1 and j["match"] == "good"


def test_near_copy_beats_the_check_but_not_if_surety_is_too_high(shop, monkeypatch):
    app = shop.app
    monkeypatch.setattr(app, "OTHER_PROB", 0.0)          # the check always says "not a product"
    assert search(shop, shop.emb[1]).json()["match"] == "good"      # SURE_SCORE protects real catalog photos
    monkeypatch.setattr(app, "SURE_SCORE", 1.1)
    assert search(shop, shop.emb[1]).json()["match"] == "none"
