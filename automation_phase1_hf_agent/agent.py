"""
Topic 2 — AI for Design Verification Agent
Brain : Qwen/Qwen2.5-Coder-14B-Instruct  (HuggingFace Inference API)
Author:

Entry point: generate_testbench(spec: str, rtl_dir: str) -> str

The generated Verilog testbench:
  PASS  for the single correct RTL implementation
  FAIL  for all incorrect implementations

Algorithm
---------
  1. Load all .v files from rtl_dir (excluding files with "tb" in name)
  2. Extract module signature from the first RTL file
  3. Call Qwen to generate an initial testbench
  4. Simulate the TB against every RTL with iverilog + vvp
  5. If exactly 1 RTL passes -> done
  6. Otherwise feed simulation feedback back to Qwen and regenerate (up to MAX_ITER)
  7. Return the best testbench seen across all iterations
"""

from __future__ import annotations

import logging
import os
import re
import subprocess
import tempfile
from pathlib import Path

# -- Optional: load .env automatically if python-dotenv is installed -----------
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass   # fine -- user can set HF_TOKEN in the shell or IDE

from huggingface_hub import InferenceClient

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  [%(levelname)s]  %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("verification_agent")

# ---------------------------------------------------------------------------
# Config  (all overridable via environment variables)
# ---------------------------------------------------------------------------
HF_MODEL   = os.environ.get("HF_MODEL",           "Qwen/Qwen2.5-Coder-14B-Instruct")
MAX_ITER   = int(os.environ.get("AGENT_MAX_ITER",  "3"))
TIMEOUT    = int(os.environ.get("AGENT_TIMEOUT",   "30"))
MAX_TOKENS = int(os.environ.get("AGENT_MAX_TOKENS","2048"))


# ---------------------------------------------------------------------------
# HuggingFace client
# ---------------------------------------------------------------------------
def get_client() -> InferenceClient:
    token = os.environ.get("HF_TOKEN")
    if not token:
        log.warning(
            "HF_TOKEN not set. Anonymous HF access is rate-limited. "
            "Set HF_TOKEN in .env or your IDE environment."
        )
    return InferenceClient(model=HF_MODEL, token=token)


# ---------------------------------------------------------------------------
# LLM wrapper
# ---------------------------------------------------------------------------
def call_llm(client: InferenceClient, system_prompt: str, user_prompt: str) -> str:
    """Call chat-completion and return the assistant reply string."""
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user",   "content": user_prompt},
    ]
    log.debug("Sending request to %s  (max_tokens=%d)", HF_MODEL, MAX_TOKENS)
    response = client.chat_completion(
        messages=messages,
        max_tokens=MAX_TOKENS,
        temperature=0.2,
    )
    return response.choices[0].message.content.strip()


# ---------------------------------------------------------------------------
# Verilog extraction
# ---------------------------------------------------------------------------
def extract_verilog(text: str) -> str:
    """
    Pull the first ```verilog ... ``` code block from LLM output.
    Falls back to stripping all markdown fences.
    """
    m = re.search(
        r"```(?:verilog|systemverilog)?\s*(.*?)```",
        text, re.DOTALL | re.IGNORECASE
    )
    if m:
        return m.group(1).strip()
    lines = [l for l in text.splitlines() if not l.strip().startswith("```")]
    return "\n".join(lines).strip()


# ---------------------------------------------------------------------------
# Module signature extractor
# ---------------------------------------------------------------------------
def extract_module_signature(rtl_file: str) -> str:
    """Return the 'module <name> ( ... );' header so the LLM knows the ports."""
    try:
        content = Path(rtl_file).read_text(errors="ignore")
        m = re.search(
            r"(module\s+\w+\s*(?:#\s*\([^)]*\)\s*)?\([^;]*\)\s*;)",
            content, re.DOTALL
        )
        if m:
            return m.group(1).strip()
    except Exception as exc:
        log.warning("Could not read %s: %s", rtl_file, exc)
    return ""


# ---------------------------------------------------------------------------
# RTL file discovery
# ---------------------------------------------------------------------------
def list_rtl_files(rtl_dir: str) -> list[str]:
    """Sorted list of .v files in rtl_dir, skipping anything with 'tb' in the name."""
    return sorted(
        str(p) for p in Path(rtl_dir).rglob("*.v")
        if "tb" not in p.name.lower()
    )


# ---------------------------------------------------------------------------
# iverilog + vvp simulation
# ---------------------------------------------------------------------------
def simulate(tb_code: str, rtl_file: str, timeout: int = TIMEOUT) -> dict:
    """
    Compile and run one testbench against one RTL file.

    Returns dict with keys:
      passed        bool   True iff "ALL TESTS PASSED" in output and no FAIL string
      stdout        str
      stderr        str
      compile_error bool
    """
    with tempfile.TemporaryDirectory() as tmp:
        tb_path  = os.path.join(tmp, "tb.v")
        out_path = os.path.join(tmp, "sim.out")

        Path(tb_path).write_text(tb_code)

        # Compile
        compile_res = subprocess.run(
            ["iverilog", "-g2005", "-o", out_path, tb_path, rtl_file],
            capture_output=True, text=True, timeout=timeout,
        )
        if compile_res.returncode != 0:
            return {
                "passed": False,
                "stdout": "",
                "stderr": compile_res.stderr,
                "compile_error": True,
            }

        # Simulate
        sim_res = subprocess.run(
            ["vvp", out_path],
            capture_output=True, text=True, timeout=timeout,
        )
        combined = sim_res.stdout + sim_res.stderr
        passed   = ("ALL TESTS PASSED" in combined) and ("FAIL" not in combined.upper())
        return {
            "passed":        passed,
            "stdout":        sim_res.stdout,
            "stderr":        sim_res.stderr,
            "compile_error": False,
        }


# ---------------------------------------------------------------------------
# Batch evaluator
# ---------------------------------------------------------------------------
def evaluate_testbench(tb: str, rtl_files: list[str]) -> dict:
    """
    Run the testbench against every RTL file.

    Returns dict with keys:
      results   dict  {rtl_path: simulate() result}
      pass_list list  rtl paths that passed
      fail_list list  rtl paths that failed
    """
    results = {}
    for rtl in rtl_files:
        try:
            results[rtl] = simulate(tb, rtl)
        except subprocess.TimeoutExpired:
            results[rtl] = {"passed": False, "stdout": "", "stderr": "TIMEOUT", "compile_error": False}
        except Exception as exc:
            results[rtl] = {"passed": False, "stdout": "", "stderr": str(exc), "compile_error": False}

    pass_list = [r for r, v in results.items() if     v["passed"]]
    fail_list = [r for r, v in results.items() if not v["passed"]]
    return {"results": results, "pass_list": pass_list, "fail_list": fail_list}


# ---------------------------------------------------------------------------
# Prompts
# ---------------------------------------------------------------------------
SYSTEM_PROMPT = """\
You are a senior RTL verification engineer with deep expertise in Verilog.
Your job is to write a complete, self-contained Verilog testbench that
rigorously verifies a digital hardware module.

RULES you must follow strictly:
1. Output ONLY Verilog code inside a ```verilog ... ``` block.  No other text.
2. Use ONLY Verilog-2005 syntax (no SystemVerilog). iverilog -g2005 must compile it.
3. Instantiate the DUT using EXACTLY the module name and port names from the signature.
4. When ALL tests pass, print the exact string (do not change it):
       $display("ALL TESTS PASSED");
5. On the FIRST failure, print:
       $display("FAIL: <clear reason>");
   then immediately call $finish.
6. Cover: reset behaviour, typical vectors, boundary/corner cases, overflow,
   back-to-back transitions, and any sequence described in the spec.
7. Use a clock with a defined period for sequential designs (e.g., 10ns period).
8. Use a single top-level initial block to avoid race conditions.
"""


def _gen_prompt(spec: str, sig: str) -> str:
    return (
        "=== HARDWARE SPECIFICATION ===\n"
        f"{spec}\n\n"
        "=== MODULE SIGNATURE (extracted verbatim from an RTL file) ===\n"
        f"{sig}\n\n"
        "Write the testbench now."
    )


def _refine_prompt(spec: str, sig: str, tb: str,
                   pass_samples: list[str], fail_samples: list[str]) -> str:
    pass_txt = "\n".join(pass_samples) if pass_samples else "  (none passed)"
    fail_txt = "\n".join(fail_samples) if fail_samples else "  (none failed)"
    return (
        "The testbench below did NOT achieve perfect discrimination.\n\n"
        "=== SPECIFICATION ===\n"
        f"{spec}\n\n"
        "=== MODULE SIGNATURE ===\n"
        f"{sig}\n\n"
        "=== CURRENT TESTBENCH ===\n"
        f"```verilog\n{tb}\n```\n\n"
        "=== SIMULATION RESULTS ===\n"
        f"RTLs that PASSED (exactly 1 should pass):\n{pass_txt}\n\n"
        f"RTLs that FAILED (first 3, stderr/stdout snippet):\n{fail_txt}\n\n"
        "Diagnose and fix:\n"
        "- If 0 passed: testbench is too strict or wrong. Check reset, clock, "
        "  and give the DUT enough cycles to respond.\n"
        "- If >1 passed: add vectors that expose subtle bugs — off-by-one, "
        "  wrong precedence, missing reset, wrong FSM transitions, etc.\n\n"
        "Rewrite the testbench from scratch. "
        "Output ONLY the improved ```verilog ... ``` block."
    )


# ---------------------------------------------------------------------------
# Public API  <-- hackathon entry point
# ---------------------------------------------------------------------------
def generate_testbench(spec: str, rtl_dir: str) -> str:
    """
    Generate a discriminating Verilog testbench.

    Parameters
    ----------
    spec    : natural-language hardware specification
    rtl_dir : directory containing the RTL .v files (31 files, 1 correct)

    Returns
    -------
    str : complete Verilog testbench
    """
    client    = get_client()
    rtl_files = list_rtl_files(rtl_dir)

    if not rtl_files:
        raise FileNotFoundError(f"No .v files found under: {rtl_dir}")

    log.info("Found %d RTL files in %s", len(rtl_files), rtl_dir)

    sig = extract_module_signature(rtl_files[0])
    log.info("Module signature: %s", sig[:120])

    # Initial generation
    log.info("Calling %s for initial testbench...", HF_MODEL)
    raw = call_llm(client, SYSTEM_PROMPT, _gen_prompt(spec, sig))
    tb  = extract_verilog(raw)

    best_tb    = tb
    best_score = float("inf")   # |pass_count - 1|; 0 is perfect

    for iteration in range(MAX_ITER):
        log.info("-- Iteration %d/%d: simulating %d RTLs...",
                 iteration + 1, MAX_ITER, len(rtl_files))

        ev        = evaluate_testbench(tb, rtl_files)
        pass_list = ev["pass_list"]
        fail_list = ev["fail_list"]
        score     = abs(len(pass_list) - 1)

        log.info("   Passing: %d/%d  (ideal=1, score=%d)",
                 len(pass_list), len(rtl_files), score)

        for rtl, res in ev["results"].items():
            status = "PASS" if res["passed"] else ("CE" if res["compile_error"] else "FAIL")
            log.debug("   %s  %s", status, Path(rtl).name)

        if score == 0:
            log.info("Perfect discriminability achieved!")
            return tb

        if score < best_score:
            best_score = score
            best_tb    = tb

        if iteration < MAX_ITER - 1:
            log.info("   Refining with feedback...")
            pass_samples = [
                f"  {Path(r).name}: PASSED\n"
                f"    stdout: {ev['results'][r]['stdout'][:300]}"
                for r in pass_list[:3]
            ]
            fail_samples = [
                f"  {Path(r).name}: "
                f"{'COMPILE ERROR' if ev['results'][r]['compile_error'] else 'FAILED'}\n"
                f"    stderr: {ev['results'][r]['stderr'][:300]}"
                for r in fail_list[:3]
            ]
            raw = call_llm(
                client, SYSTEM_PROMPT,
                _refine_prompt(spec, sig, tb, pass_samples, fail_samples),
            )
            tb = extract_verilog(raw)

    log.warning(
        "Did not reach perfect discriminability after %d iterations. "
        "Returning best TB (score=%d).", MAX_ITER, best_score
    )
    return best_tb


# ---------------------------------------------------------------------------
# CLI  --  python agent.py spec.txt rtl_dir/ [-o output.v] [-v]
# ---------------------------------------------------------------------------
def _cli() -> None:
    import argparse

    parser = argparse.ArgumentParser(
        description="Verification Agent: auto-generate a discriminating Verilog testbench"
    )
    parser.add_argument("spec",
        help="Path to the natural-language spec (.txt or .yaml)")
    parser.add_argument("rtl_dir",
        help="Directory with the RTL .v files")
    parser.add_argument("-o", "--output", default="generated_tb.v",
        help="Output testbench file (default: generated_tb.v)")
    parser.add_argument("-v", "--verbose", action="store_true",
        help="Enable DEBUG logging")
    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    spec_text = Path(args.spec).read_text()
    tb        = generate_testbench(spec_text, args.rtl_dir)

    Path(args.output).write_text(tb)
    log.info("Testbench written to: %s", args.output)

    print("\n" + "=" * 60)
    print(tb)
    print("=" * 60)
    print(f"\nSaved to {args.output}")


if __name__ == "__main__":
    _cli()
