############################################################
##### Project 5 - LLM (ASU AIR) classification of MNIST ####
############################################################
# AI citation: <PASTE YOUR AI CHAT LINK HERE>
# Other resources: OpenAI Python SDK docs, torchvision MNIST docs,
#                  Python concurrent.futures docs, class lecture code.

# ---- "BEFORE" printout: run the script once, then hard-code your real numbers here ----
print("FirstName LastName")                              # TODO: your name
print("gemma4-31b-it with 8 batches")                    # TODO: your model / batches
print("1K Images  00.00% Accuracy")                       # TODO: your numbers
print("1.1K Images  00.00% Accuracy")                    # TODO: your numbers
print("0.0 mins")                                         # TODO: your runtime
print("-" * 40)

import base64
import io
import re
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from openai import OpenAI
from torchvision import datasets

NAME = "FirstName LastName"       # TODO
MODEL = "gemma4-31b-it"           # one model only
NUM_BATCHES = 8                   # parallel batches (threads); tune by trial and error
N_IMAGES = 1000                   # base number of images
N_IMAGES_110 = int(N_IMAGES * 1.1)  # 110% of the base number

# Client reads OPENAI_API_KEY and OPENAI_BASE_URL from the environment
client = OpenAI()

# Load MNIST from the grader's current directory (must already be downloaded)
testset = datasets.MNIST(root='./', download=False, train=False)

# Fixed random subset (seeded) so results are repeatable; first N_IMAGES is a
# prefix of the N_IMAGES_110 subset, so one pass gives both accuracies.
rng = np.random.default_rng(0)
indices = rng.permutation(len(testset))[:N_IMAGES_110]


def to_data_url(pil_img):
    """Upscale the 28x28 digit (easier for the vision model) and encode as base64 PNG."""
    img = pil_img.resize((112, 112))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def classify(idx, retries=3):
    """Ask the LLM for the digit in one image; return int 0-9 (or -1 if it fails)."""
    img, _ = testset[int(idx)]
    content = [
        {"type": "text",
         "text": "This image shows one handwritten digit (0-9). Reply with only that single digit."},
        {"type": "image_url", "image_url": {"url": to_data_url(img)}},
    ]
    for attempt in range(retries):
        try:
            r = client.chat.completions.create(
                model=MODEL,
                messages=[{"role": "user", "content": content}],
                max_tokens=8,
                temperature=0,
            )
            m = re.search(r"\d", r.choices[0].message.content or "")
            if m:
                return int(m.group())
        except Exception:
            time.sleep(1 + attempt)  # brief backoff, then retry
    return -1


def run_batch(batch_idx):
    """One batch = one thread working through its share of the images."""
    return [classify(i) for i in batch_idx]


def fmt_count(n):
    return f"{n / 1000:.2f}".rstrip("0").rstrip(".") + "K" if n >= 1000 else str(n)


def main():
    start = time.time()

    # Split the indices into nearly equal batches (balanced) and run them in parallel
    batches = np.array_split(indices, NUM_BATCHES)
    with ThreadPoolExecutor(max_workers=NUM_BATCHES) as pool:
        results = list(pool.map(run_batch, batches))
    preds = np.array([p for b in results for p in b])  # order preserved
    labels = np.array([testset[int(i)][1] for i in indices])

    acc_100 = 100 * np.mean(preds[:N_IMAGES] == labels[:N_IMAGES])
    acc_110 = 100 * np.mean(preds == labels)
    mins = (time.time() - start) / 60

    print(NAME)
    print(f"{MODEL} with {NUM_BATCHES} batches")
    print(f"{fmt_count(N_IMAGES)} Images  {acc_100:.2f}% Accuracy")
    print(f"{fmt_count(N_IMAGES_110)} Images  {acc_110:.2f}% Accuracy")
    print(f"{mins:.1f} mins")


if __name__ == "__main__":
    main()
