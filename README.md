# SnapShop: search a shop by photo (AI + GPU)

A small online shop where you **upload a photo and get the most similar products**.
The AI part uses **CLIP** (an image model) to turn every product photo into 512 numbers.
Building that index runs on a **GPU** (Google Colab, Tesla T4). The website and API run on a normal PC.

> Built step by step as a learning project. Not deployed: it runs on your own computer.

## What it does

- Browse 2,000 fashion products with categories and paging.
- **Search by photo**: drop or choose a photo, get the 8 most similar products with a match percentage.
- Says **"No match"** when the photo is not a shop product (for example a car) or nothing in the shop is close.
- Shows how long the search took.

## How it works

```
 Google Colab (Tesla T4 GPU)                   Your PC (CPU only)
 +-----------------------------+      +-----------------------------------------------+
 | 2,000 product photos        |      |  React website  --->  FastAPI + CLIP (CPU)    |
 |   -> CLIP model on the GPU  | ---> |  (port 5173)          (port 8000)             |
 |   -> embeddings.npy         | zip  |  uploads a photo      embeds it, compares it  |
 +-----------------------------+      |                       with embeddings.npy     |
        notebooks/*.ipynb             +-----------------------------------------------+
```

1. The notebook embeds all product photos once, on the GPU, and saves `embeddings.npy` and `meta.json`.
2. When someone uploads a photo, the API embeds it with the same model and finds the closest products
   (cosine similarity).
3. Two safety checks stop silly answers (see "No match" below).

The GPU is used for **building the index** (many photos at once). A single search runs on the CPU.

## Results

### Speed: CPU vs GPU

Model: `openai/clip-vit-base-patch32`. GPU: Colab Tesla T4. CPU: the Colab CPU.
Forward pass only (photos are prepared first). Best of 3 runs (CPU: best of 2, 32 photos; GPU: 256 photos).

![CPU vs GPU speed](docs/benchmark.png)

| Setup | Photos per second | vs best CPU |
|---|---:|---:|
| CPU, batch 1 | 3.1 | 0.3x |
| CPU, batch 32 | 11.7 | 1.0x |
| GPU fp32, batch 1 | 138.6 | 11.9x |
| GPU fp32, batch 8 | 318.9 | 27.3x |
| GPU fp32, batch 32 | 391.0 | 33.4x |
| GPU fp32, batch 64 | 380.2 | 32.5x |
| GPU fp16, batch 32 | 1598.4 | 136.6x |
| GPU fp16, batch 64 | 1510.5 | 129.1x |

- **End to end** (including decoding and resizing photos), indexing 2,000 photos took **12.9 s on the GPU**
  (154.8 photos/s) against 8.4 photos/s on the CPU: about **18x faster**.
- Half precision (fp16) was about 4x faster than fp32 on this GPU.
- A plain 4000 x 4000 matrix multiplication was about 26x faster on the GPU (1.159 s vs 0.0446 s).
- A photo search on a Windows PC **without** an NVIDIA GPU takes about 0.24 s once the model is warm
  (the very first search takes about 2.4 s).

These are single runs on free Colab hardware, so treat them as a guide, not a lab measurement.

### "No match" checks

Nearest-neighbour search always returns *something*, so the API adds two checks:

| Check | What it does |
|---|---|
| Is it a shop product? | CLIP compares the photo with sentences like "a photo of a car or vehicle". If it looks like something else, the answer is `none`. |
| How close is the best product? | Best score >= 0.80 is `good`, 0.70 to 0.80 is `weak`, below 0.70 is `none`. |

A near-copy of a catalog photo (score >= 0.90) is always trusted. The numbers (0.80, 0.70, 0.90, 0.50) are
set in `app.py` (or with the environment variables `GOOD_SCORE`, `WEAK_SCORE`, `SURE_SCORE`, `OTHER_PROB`).
They were tuned by hand on a few photos, so they may need adjusting for other catalogs.
For example, a photo of false eyelashes scored 0.65 and returned `none`, because the catalog has no such product.

## Tech stack

| Part | Tools |
|---|---|
| AI | CLIP (`transformers`, PyTorch), NumPy |
| API | Python 3.12, FastAPI, Uvicorn |
| Website | React 19, TypeScript, Vite, Tailwind CSS 4 |
| GPU work | Google Colab (Tesla T4) |
| Tests | pytest (API) |

## API

| Call | What it does |
|---|---|
| `GET /api/health` | Status, number of products, device (`cpu` or `cuda`) |
| `GET /api/products?limit=&offset=&category=` | Paged product list (limit 1-100) |
| `GET /api/categories` | Categories with counts |
| `GET /api/products/{id}` | One product |
| `GET /api/products/{id}/similar?limit=` | Products similar to a catalog product |
| `POST /api/search/image?limit=` | Upload a photo (`file`, up to 5 MB, max 6000 px) and get matches |
| `GET /images/{id}.jpg` | Small product photo |

Interactive docs: http://localhost:8000/docs

## Run it on your computer (Windows)

You need Python 3.12 and Node.js.

1. **Get the data.** Open `notebooks/gpu_indexing_and_benchmark.ipynb` in Google Colab, choose a **T4 GPU**,
   run the cells, and download `gpu-shop-data.zip`. Unzip it in the project folder so that
   `data/embeddings.npy`, `data/meta.json` and `data/images/` exist.
   The photos come from the Hugging Face dataset `ceyda/fashion-products-small`.
   Its page states no license, so the photos and the numbers made from them are **not** included in this repository.
2. **Install the API** (about 5 to 10 minutes, one time):
   ```
   python -m venv .venv
   .venv\Scripts\activate
   pip install torch --index-url https://download.pytorch.org/whl/cpu
   pip install -r requirements.txt
   ```
3. **Install the website** (one time): `cd web` then `npm install`.
4. **Start everything:** double-click `start-all.bat`, or run `run-api.bat` first and `run-web.bat` after it.
   Open http://localhost:5173.

## Tests

```
pip install -r requirements-dev.txt
python -m pytest
```

18 tests check paging, input validation, the match levels, the "not a shop product" check, upload limits and CORS.
They use a tiny fake catalog and a fake AI model, so they need no downloads and run in about a second.

## Project structure

```
app.py                      the API
tests/                      API tests
notebooks/                  Colab notebook (GPU indexing + benchmark)
docs/                       benchmark chart and numbers
web/                        React website
run-api.bat, run-web.bat, start-all.bat   Windows helpers
```

## Limits and ideas

- The dataset has no product names or prices, so cards show the category and gender only.
- The GPU builds the index offline. Live searches run on the CPU. A deployed version with a GPU server would be a next step.
- No login, rate limit or HTTPS: it is a local demo.
- Ideas: search by text ("black leather bag") with CLIP's text side, a vector index (FAISS) for much bigger catalogs.
