##############################################################
# Independent Blind Labeling baseline (NOT submitted).        #
# Same images, same Labeling persona/query and threads as the #
# project file, but no class sharing and no Unifier: every    #
# image is labeled on its own. Accuracy uses the same Mapper. #
##############################################################
import sys
import time
import random
import threading
from concurrent.futures import ThreadPoolExecutor

# Reuse the prompts/helpers from the project file without running it:
# read the file and execute only the part before "Main run".
SRC = open("projectfinal_DivyaShree_Tala.py", encoding="utf-8").read()
SRC = SRC.split("#                          Main run")[0]
SRC = SRC.replace("print_results(AGENT_ACC_TXT, RUNTIME_TXT)", "")
SRC = "\n".join(l for l in SRC.splitlines() if not l.startswith("print_agent(")
                and not l.startswith("            LABEL_PERSONA") and l != "print()")
exec(SRC)

start = time.time()
dataset = datasets.CIFAR10(root='./CIFAR10_data', train=True, download=False)
random.seed(SEED)
picked = random.sample(range(len(dataset)), N_IMAGES)
images = [dataset[i][0] for i in picked]
true_labels = [dataset.classes[dataset[i][1]] for i in picked]

predictions = {}
lock = threading.Lock()
shares = [[(p, images[p]) for p in range(t, N_IMAGES, NUM_THREADS)]
          for t in range(NUM_THREADS)]

stop = threading.Event()
threading.Thread(target=progress_printer, args=(stop,), daemon=True).start()
with ThreadPoolExecutor(max_workers=NUM_THREADS) as pool:
    list(pool.map(lambda w: labeling_agent(w, set()), shares))   # no shared classes
stop.set()

raw = [predictions[p] for p in range(N_IMAGES)]
exact = 100 * sum(r == t for r, t in zip(raw, true_labels)) / N_IMAGES
mapping = mapper_agent(set(raw), dataset.classes)
mapped = 100 * sum(mapping.get(r, r) == t for r, t in zip(raw, true_labels)) / N_IMAGES

print(f"Distinct labels produced: {len(set(raw))}")
print(f"Independent Blind Accuracy (exact match): {exact:.2f}% ({N_IMAGES:,} images)")
print(f"Independent Blind Accuracy (with Mapper): {mapped:.2f}% ({N_IMAGES:,} images)")
print(f"Runtime = {(time.time() - start) / 60:.1f} mins")
