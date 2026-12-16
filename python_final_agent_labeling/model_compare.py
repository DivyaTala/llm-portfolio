##############################################################
# Trial script (NOT submitted): compare vision models on a   #
# small sample, labeling each image independently.            #
# Usage: python model_compare.py [n_images] [model ...]        #
##############################################################
import sys
import time
import random
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

SRC = open("projectfinal_DivyaShree_Tala.py", encoding="utf-8").read()
SRC = SRC.split("#                          Main run")[0]
SRC = SRC.replace("print_results(AGENT_ACC_TXT, RUNTIME_TXT)", "")
SRC = "\n".join(l for l in SRC.splitlines() if not l.startswith("print_agent(")
                and not l.startswith("            LABEL_PERSONA") and l != "print()")
exec(SRC)

n = int(sys.argv[1]) if len(sys.argv) > 1 else 40
models = sys.argv[2:] or ["gemma4-31b-it", "qwen3-vl-32b", "llama4-maverick-17b", "llama4-scout-17b"]

dataset = datasets.CIFAR10(root='./CIFAR10_data', train=True, download=False)
random.seed(7)
picked = random.sample(range(len(dataset)), n)
imgs = [dataset[i][0] for i in picked]
truth = [dataset.classes[dataset[i][1]] for i in picked]


def label_one(args):
    model, img = args
    content = [{"type": "text", "text": LABEL_QUERY_FIRST},
               {"type": "image_url", "image_url": {"url": image_to_data_url(img)}}]
    t = time.time()
    raw = ask_llm(model, LABEL_PERSONA, content, max_tokens=60)
    reply = parse_json(raw)
    label = clean_label(reply.get("label", "")) if isinstance(reply, dict) else "unknown"
    return label, time.time() - t, raw


for model in models:
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=8) as pool:
        out = list(pool.map(label_one, [(model, im) for im in imgs]))
    labels = [o[0] for o in out]
    exact = sum(l == t for l, t in zip(labels, truth))
    mapping = mapper_agent(set(labels), dataset.classes)
    mapped = sum(mapping.get(l, l) == t for l, t in zip(labels, truth))
    print(f"\n=== {model}: exact {100*exact/n:.0f}% | mapped {100*mapped/n:.0f}% | "
          f"{len(set(labels))} distinct | avg {sum(o[1] for o in out)/n:.1f}s/query | "
          f"wall {time.time()-t0:.0f}s | unknown {labels.count('unknown')}")
    print("   labels:", dict(Counter(labels).most_common()))
    if labels.count("unknown"):
        print("   sample bad reply:", repr([o[2] for o in out if o[0] == "unknown"][0][:200]))
