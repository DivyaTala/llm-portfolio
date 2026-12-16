##############################################################
# EEE 419/591 Project Final - Agent-Based Blind Labeling      #
# DivyaShree Tala                                             #
##############################################################
# AI citation: https://claude.ai/share/bb9990e2-8d9b-4122-aa35-769a272a6765

##############################################################
#  Hard-coded results + agent descriptions, printed BEFORE    #
#  any package is imported, as the assignment requires.       #
#  Results come from my final 1,000-image runs. The           #
#  Independent Blind Labeling baseline was run separately     #
#  and is not part of this file.                              #
##############################################################
NAME = "DivyaShree Tala"
INDEP_ACC_TXT = "65.2%"        # independent baseline (separate run, exact match)
AGENT_ACC_TXT = "90.3%"        # this file's final run
RUNTIME_TXT = "3.5 mins"       # this file's final run
N_IMAGES_TXT = "1,000"

NUM_THREADS = 8                        # = number of Labeling agents
LABEL_MODEL = "llama4-scout-17b"       # all Labeling agents use this model
UNIFIER_MODEL = "gpt-oss-120b"
MAPPER_MODEL = "gpt-oss-120b"

### Labeling agent persona (system message):
LABEL_PERSONA = (
    "You are an image labeling agent and one of several agents working in "
    "parallel on the same collection of photographs. Your duty is to look at "
    "one small, low-resolution photograph at a time and name the single main "
    "object it shows. Every photograph contains exactly one object. The "
    "photographs are tiny and blurry, so rely on overall shape, color, "
    "context and background to decide what the object is. Do not try to "
    "guess the dataset that this image is picked from as it might not "
    "resemble any of the datasets available online. Do not mention datasets, "
    "do not explain your reasoning, and always answer with the exact JSON "
    "format you are asked for and nothing else."
)

### Labeling query for the FIRST iteration (no classes known yet):
LABEL_QUERY_FIRST = (
    "Identify the single main object in the attached photograph. Answer with "
    "the everyday basic-level category name that an ordinary person would "
    "use for it: one common English noun, singular, lowercase, one or two "
    "words at most. Do not give a breed, species, make, model, brand, color, "
    "size or any other adjective; give the general kind of thing instead. "
    "Reply with only this JSON and nothing else: {\"label\": \"<name>\"}"
)

### Labeling query for iteration 2 onwards ({classes_set} is filled in):
LABEL_QUERY_NEXT = (
    "Identify the single main object in the attached photograph. Other "
    "agents labeling photographs from the same collection have already "
    "agreed on the following category names:\n{classes_set}\n"
    "If the object belongs to one of these categories, reply with that "
    "category name copied exactly, character for character, even if you "
    "would normally call it something slightly different (a synonym, a more "
    "specific kind, or a more casual word all count as belonging). Only if "
    "the object clearly does not belong to any category in the list, create "
    "a new category name: one common English noun, singular, lowercase, one "
    "or two words, the everyday basic-level name an ordinary person would "
    "use, with no breed, make, model, color or other adjective. "
    "Reply with only this JSON and nothing else: {\"label\": \"<name>\"}"
)

### Unifier agent persona and query:
UNIFIER_PERSONA = (
    "You are a text processing agent that keeps a shared vocabulary of "
    "object category names consistent. Several image labeling agents work "
    "in parallel and cannot see each other, and each request they make is "
    "stateless, so they often give different names to the same kind of "
    "object (synonyms, plural forms, spelling variants, more specific "
    "sub-types, or more casual words). Your duty is to merge such names "
    "into one canonical name per real category, so that every photograph "
    "of the same kind of object ends up with exactly the same label. Do not "
    "try to guess the dataset that these labels come from as it might not "
    "resemble any of the datasets available online. Answer only with the "
    "exact JSON format you are asked for."
)

UNIFIER_QUERY = (
    "The following are object category labels produced by parallel image "
    "labeling agents. Each label is followed by how many photographs "
    "received it so far. Labels marked [existing] are the canonical "
    "categories agreed on in earlier rounds; the others are new this "
    "round.\n{labels_with_counts}\n\n"
    "Give me a unified set of labels by following these rules:\n"
    "1. Merge labels that name the same kind of object: synonyms, singular "
    "or plural forms, spelling variants, casual and formal words, and "
    "specific sub-types (a breed, species, make or model) of a more general "
    "everyday category that is also present or clearly implied.\n"
    "2. Use the everyday basic-level category as the canonical name: one "
    "common English noun, singular, lowercase. Prefer keeping an [existing] "
    "name when it fits, so that earlier labels stay stable, and otherwise "
    "prefer the name with the higher count.\n"
    "3. Near-synonyms that ordinary people use interchangeably for the same "
    "kind of thing MUST be merged into one name, even if an expert could "
    "draw a fine distinction between them (for example by size or by use). "
    "The photographs are tiny and blurry, so such fine distinctions cannot "
    "be seen reliably and keeping both names only splits one real category "
    "in two.\n"
    "4. Do NOT merge categories that an ordinary person would call "
    "different kinds of things, even if they are related (for example a "
    "lamp and a chair, or a cup and a bowl). Do not merge into very broad "
    "words like 'thing', 'item' or 'object'.\n"
    "5. Every input label must appear exactly once as a key in the mapping.\n"
    "Reply with only this JSON and nothing else:\n"
    "{\"mapping\": {\"<input label>\": \"<canonical label>\", ...}, "
    "\"classes\": [\"<canonical label>\", ...]}"
)

### Mapper agent persona and query:
MAPPER_PERSONA = (
    "You are a text processing agent that evaluates an automatic image "
    "labeling system. Your duty is to match the category names the system "
    "discovered on its own to the official category names of the answer "
    "key, so accuracy can be measured fairly. You only match names that "
    "mean the same thing or where one is clearly a kind of the other; you "
    "never force a match between names that refer to different things. "
    "Answer only with the exact JSON format you are asked for."
)

MAPPER_QUERY = (
    "Map each estimated class name to the true class name that means the "
    "same thing (a synonym, a variant spelling, or a more specific kind of "
    "that true class, or a near-synonym that people use interchangeably "
    "with it). Several estimated names may map to the same true class, and "
    "an estimated name must still be mapped even if it is not an exact "
    "match. If an estimated name does not clearly correspond to any true "
    "class, map it to itself unchanged. Every estimated name must "
    "appear exactly once as a key.\nEstimated: {estimated_classes}\n"
    "True: {true_classes}\n"
    "Reply with only this JSON and nothing else: "
    "{\"<estimated name>\": \"<true name or unchanged name>\", ...}"
)


def wrap_text(text, width=70, indent="      "):
    """Wrap text to lines of at most `width` characters (no imports)."""
    lines = []
    for paragraph in text.split("\n"):
        line = ""
        for word in paragraph.split(" "):
            if line and len(line) + 1 + len(word) > width:
                lines.append(indent + line)
                line = word
            else:
                line = word if not line else line + " " + word
        lines.append(indent + line)
    return "\n".join(lines)


def print_agent(title, persona, query):
    print(("====== " + title + ": ").ljust(64, "="))
    print("Persona:")
    print(wrap_text('"' + persona + '"'))
    print()
    print("Query:")
    print(wrap_text('"' + query + '"'))
    print()


def print_results(agent_acc, runtime):
    print(NAME)
    print("Independent Blind Accuracy: " + INDEP_ACC_TXT + " (" + N_IMAGES_TXT + " images)")
    print("Agent-Based Blind Accuracy: " + agent_acc + " (" + N_IMAGES_TXT + " images)")
    print("Total Runtime = " + runtime)


print_results(AGENT_ACC_TXT, RUNTIME_TXT)
print()
print_agent(str(NUM_THREADS) + " Labeling Agents - " + LABEL_MODEL + " (iter 2+)",
            LABEL_PERSONA, LABEL_QUERY_NEXT)
print_agent("One Unifier Agent - " + UNIFIER_MODEL, UNIFIER_PERSONA, UNIFIER_QUERY)
print_agent("One Mapper Agent - " + MAPPER_MODEL, MAPPER_PERSONA, MAPPER_QUERY)

##############################################################
#                     Imports start here                     #
##############################################################
import base64
import io
import json
import random
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from openai import OpenAI
from PIL import Image
from torchvision import datasets

### Settings
N_IMAGES = 1000                # images picked at random (at most 1,000)
SEED = 419                     # reproducible random pick
UPSCALE = 128                  # 32x32 images are upscaled so the model sees more
FIRST_ITER_PER_THREAD = 3      # small first iteration to discover classes quickly
PER_THREAD_PER_ITER = 15       # images each Labeling agent handles per later iteration
PROGRESS_SECONDS = 120         # progress line every ~2 minutes
MAX_RETRIES = 3

client = OpenAI(timeout=60.0)   # 60 s per request; reads OPENAI_API_KEY and OPENAI_BASE_URL from the environment


##############################################################
#                      Helper functions                      #
##############################################################
def image_to_data_url(img):
    """PIL image -> upscaled PNG -> base64 data URL for the API."""
    img = img.resize((UPSCALE, UPSCALE), Image.BICUBIC)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def ask_llm(model, persona, content, max_tokens=400):
    """Send one stateless query; retry a few times on errors."""
    for attempt in range(MAX_RETRIES):
        try:
            resp = client.chat.completions.create(
                model=model,
                messages=[{"role": "system", "content": persona},
                          {"role": "user", "content": content}],
                temperature=0,
                max_tokens=max_tokens,
            )
            return resp.choices[0].message.content or ""
        except Exception as err:
            if attempt == MAX_RETRIES - 1:
                print("  query failed:", err)
                return ""
            time.sleep(2 * (attempt + 1))


def parse_json(text):
    """Pull the JSON object out of a model reply. Only top-level objects
    count (a dict nested inside another is never returned on its own);
    if the reply has several, the last one is its final answer."""
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    decoder = json.JSONDecoder()
    found = None
    i = text.find("{")
    while i != -1:
        try:
            obj, end = decoder.raw_decode(text, i)
            if isinstance(obj, dict):
                found = obj
            i = text.find("{", end)        # skip past the whole object
        except json.JSONDecodeError:
            i = text.find("{", i + 1)
    return found


def clean_label(label):
    label = str(label).strip().lower().strip(" .\"'")
    return label if label else "unknown"


##############################################################
#                        The agents                          #
##############################################################
def labeling_agent(work, classes):
    """One Labeling agent (one thread): labels its images one query each.
    `work` is a list of (position, PIL image)."""
    if classes:
        query = LABEL_QUERY_NEXT.replace("{classes_set}", ", ".join(sorted(classes)))
    else:
        query = LABEL_QUERY_FIRST
    results = []
    for pos, img in work:
        content = [{"type": "text", "text": query},
                   {"type": "image_url", "image_url": {"url": image_to_data_url(img)}}]
        reply = parse_json(ask_llm(LABEL_MODEL, LABEL_PERSONA, content, max_tokens=60))
        label = clean_label(reply.get("label", "")) if isinstance(reply, dict) else "unknown"
        results.append((pos, label))
        with lock:
            predictions[pos] = label
    return results


def unifier_agent(classes, counts):
    """Merge differently-named but equivalent labels. Returns (mapping, classes)."""
    counts = {l: n for l, n in counts.items() if l != "unknown"}   # failed calls are not a class
    lines = []
    for label, n in sorted(counts.items(), key=lambda kv: -kv[1]):
        tag = " [existing]" if label in classes else ""
        lines.append("- " + label + " (" + str(n) + ")" + tag)
    query = UNIFIER_QUERY.replace("{labels_with_counts}", "\n".join(lines))
    reply = parse_json(ask_llm(UNIFIER_MODEL, UNIFIER_PERSONA, query, max_tokens=6000))
    if not isinstance(reply, dict) or not isinstance(reply.get("mapping"), dict):
        return {}, set(classes) | set(counts)          # keep things as they are
    mapping = {clean_label(k): clean_label(v) for k, v in reply["mapping"].items()}
    new_classes = {mapping.get(label, label) for label in counts}
    return mapping, new_classes


def mapper_agent(estimated, true_names):
    query = MAPPER_QUERY.replace("{estimated_classes}", ", ".join(sorted(estimated)))
    query = query.replace("{true_classes}", ", ".join(true_names))
    reply = parse_json(ask_llm(MAPPER_MODEL, MAPPER_PERSONA, query, max_tokens=6000))
    if not isinstance(reply, dict):
        return {}
    return {clean_label(k): clean_label(v) for k, v in reply.items()}


##############################################################
#                     Progress reporting                     #
##############################################################
def running_accuracy():
    """Rough estimate: exact string match, no Mapper call."""
    with lock:
        done = [(p, l) for p, l in predictions.items()]
    if not done:
        return 0.0, 0
    hits = sum(1 for p, l in done if l == true_labels[p])
    return 100 * hits / len(done), len(done)


def progress_printer(stop_event):
    while not stop_event.wait(PROGRESS_SECONDS):
        acc, n = running_accuracy()
        print(time.strftime("%H:%M:%S") + f" | processed {100 * n / N_IMAGES:5.1f}% "
              f"| running accuracy ~{acc:.1f}%", flush=True)


##############################################################
#                          Main run                          #
##############################################################
start = time.time()

dataset = datasets.CIFAR10(root='./CIFAR10_data', train=True, download=False)
random.seed(SEED)
picked = random.sample(range(len(dataset)), N_IMAGES)
images = [dataset[i][0] for i in picked]                       # PIL images
true_labels = [dataset.classes[dataset[i][1]] for i in picked]  # used only for scoring

predictions = {}           # position -> current label (shared by all threads)
lock = threading.Lock()
classes = set()            # consolidated class set shared across agents

stop = threading.Event()
threading.Thread(target=progress_printer, args=(stop,), daemon=True).start()

# Split the images into iterations: small first one, then equal chunks.
positions = list(range(N_IMAGES))
iterations = [positions[:NUM_THREADS * FIRST_ITER_PER_THREAD]]
step = NUM_THREADS * PER_THREAD_PER_ITER
for s in range(NUM_THREADS * FIRST_ITER_PER_THREAD, N_IMAGES, step):
    iterations.append(positions[s:s + step])

with ThreadPoolExecutor(max_workers=NUM_THREADS) as pool:
    for it_positions in iterations:
        # give each Labeling agent (thread) its share of this iteration
        shares = [[(p, images[p]) for p in it_positions[t::NUM_THREADS]]
                  for t in range(NUM_THREADS)]
        snapshot = set(classes)
        list(pool.map(lambda w: labeling_agent(w, snapshot), shares))

        # Unifier: merge this iteration's labels with the history
        with lock:
            counts = {}
            for label in predictions.values():
                counts[label] = counts.get(label, 0) + 1
        mapping, classes = unifier_agent(classes, counts)
        with lock:
            for p in predictions:
                predictions[p] = mapping.get(predictions[p], predictions[p])

stop.set()

# Mapper: estimated class names -> true class names, then final accuracy
mapping = mapper_agent(set(predictions.values()), dataset.classes)
final = [mapping.get(predictions[p], predictions[p]) for p in positions]
accuracy = 100 * sum(f == t for f, t in zip(final, true_labels)) / N_IMAGES

runtime = time.time() - start
print()
print_results(f"{accuracy:.2f}".rstrip("0").rstrip(".") + "%", f"{runtime / 60:.1f} mins")
