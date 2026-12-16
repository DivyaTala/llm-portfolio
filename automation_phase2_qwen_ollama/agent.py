
import argparse
import json
import re
import sys
from pathlib import Path

import requests

# ─── Config ───────────────────────────────────────────────────────────────────
OLLAMA_URL   = "http://localhost:11434/api/generate"
MODEL_NAME   = "qwen2.5-coder:14b"
TEMPERATURE  = 0.2
MAX_TOKENS   = 4096

# ─── Prompts ──────────────────────────────────────────────────────────────────
SYSTEM_PROMPT = """\
You are an expert RTL verification engineer specializing in SystemVerilog testbenches.
Given a design specification, you write a complete, compilable SystemVerilog testbench.

Rules you MUST follow:
1. Output ONLY the SystemVerilog code — no prose, no markdown fences, no explanations.
2. Start directly with `// <module_name>_tb.sv` as a comment, then the module.
3. Include a `timescale directive.
4. Instantiate the DUT with explicit port connections (.port_name(signal)).
5. Drive all inputs; check all outputs using $display / $error assertions.
6. Use tasks or macros for repeated stimulus sequences.
7. Include a self-checking final summary: PASS / FAIL count.
8. End simulation with $finish.
"""

USER_PROMPT_TEMPLATE = """\
Design Specification:
{spec}

Generate a complete SystemVerilog testbench for the above specification.
"""

# ─── Helpers ──────────────────────────────────────────────────────────────────

def check_ollama_running() -> bool:
    try:
        r = requests.get("http://localhost:11434", timeout=3)
        return r.status_code == 200
    except requests.ConnectionError:
        return False


def check_model_available(model: str) -> bool:
    try:
        r = requests.get("http://localhost:11434/api/tags", timeout=5)
        models = [m["name"] for m in r.json().get("models", [])]
        return any(model.split(":")[0] in m for m in models)
    except Exception:
        return False


def stream_generate(prompt: str) -> str:
    payload = {
        "model":  MODEL_NAME,
        "prompt": prompt,
        "stream": True,
        "options": {
            "temperature": TEMPERATURE,
            "num_predict": MAX_TOKENS,
        },
    }

    print("\n[agent] Generating testbench ", end="", flush=True)
    output_parts = []

    with requests.post(OLLAMA_URL, json=payload, stream=True, timeout=300) as resp:
        resp.raise_for_status()
        for line in resp.iter_lines():
            if not line:
                continue
            chunk = json.loads(line)
            token = chunk.get("response", "")
            output_parts.append(token)
            print(".", end="", flush=True)
            if chunk.get("done"):
                break

    print(" done.\n", flush=True)
    return "".join(output_parts)


def strip_markdown_fences(text: str) -> str:
    text = re.sub(r"```[\w]*\n?", "", text)
    text = re.sub(r"```", "", text)
    return text.strip()


def build_prompt(spec_text: str) -> str:
    user_msg = USER_PROMPT_TEMPLATE.format(spec=spec_text.strip())
    return f"<|im_start|>system\n{SYSTEM_PROMPT}<|im_end|>\n<|im_start|>user\n{user_msg}<|im_end|>\n<|im_start|>assistant\n"


# ─── Main ─────────────────────────────────────────────────────────────────────

def main():
    global MODEL_NAME

    parser = argparse.ArgumentParser(
        description="Verilog Testbench Agent — local Qwen2.5-Coder via Ollama"
    )
    parser.add_argument(
        "spec_file",
        type=Path,
        help="Path to the design specification file (.txt, .md, .pdf text, etc.)",
    )
    parser.add_argument(
        "-o", "--output",
        type=Path,
        default=None,
        help="Output .sv file path (default: <spec_stem>_tb.sv)",
    )
    parser.add_argument(
        "--model",
        default=MODEL_NAME,
        help=f"Ollama model tag to use (default: {MODEL_NAME})",
    )

    args = parser.parse_args()
    MODEL_NAME = args.model

    # ── Pre-flight checks ──────────────────────────────────────────────────────
    if not check_ollama_running():
        print("[ERROR] Ollama is not running. Start it with:  ollama serve")
        sys.exit(1)

    if not check_model_available(MODEL_NAME):
        print(f"[ERROR] Model '{MODEL_NAME}' not found locally.")
        print(f"        Pull it with:  ollama pull {MODEL_NAME}")
        sys.exit(1)

    spec_path: Path = args.spec_file
    if not spec_path.exists():
        print(f"[ERROR] Spec file not found: {spec_path}")
        sys.exit(1)

    # ── Read spec ──────────────────────────────────────────────────────────────
    spec_text = spec_path.read_text(encoding="utf-8")
    print(f"[agent] Loaded spec: {spec_path}  ({len(spec_text)} chars)")

    # ── Build prompt & generate ────────────────────────────────────────────────
    prompt = build_prompt(spec_text)
    raw_output = stream_generate(prompt)

    # ── Post-process ──────────────────────────────────────────────────────────
    sv_code = strip_markdown_fences(raw_output)

    # ── Write output ──────────────────────────────────────────────────────────
    out_path: Path = args.output or spec_path.with_name(spec_path.stem + "_tb.sv")
    out_path.write_text(sv_code, encoding="utf-8")
    print(f"[agent] Testbench written to: {out_path}")


if __name__ == "__main__":
    main()