import json
import numpy as np
import torch
from PIL import Image
from transformers import CLIPModel, CLIPProcessor

name = "openai/clip-vit-base-patch32"
print("PyTorch", torch.__version__, "| CUDA GPU on this PC:", torch.cuda.is_available())

model = CLIPModel.from_pretrained(name).eval()
proc = CLIPProcessor.from_pretrained(name)

meta = json.load(open("data/meta.json"))
emb = np.load("data/embeddings.npy")
print("Loaded embeddings:", emb.shape)

i = 1  # product number 1 (a watch)
im = Image.open(f"data/images/{meta[i]['id']}.jpg").convert("RGB")
with torch.no_grad():
    out = model.get_image_features(**proc(images=im, return_tensors="pt"))
    out = out if torch.is_tensor(out) else out.pooler_output
v = (out[0] / out[0].norm()).numpy()

sim = float(v @ emb[i])
print("Same photo, this PC (CPU) vs Colab GPU, similarity:", round(sim, 4))
print("RESULT:", "OK" if sim > 0.95 else "PROBLEM")

scores = emb @ v
top = scores.argsort()[::-1][:5]
print("Top 5 matches:", [(meta[j]["subCategory"], round(float(scores[j]), 3)) for j in top])
