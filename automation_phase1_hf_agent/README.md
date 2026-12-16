# Topic 2 Verification Agent — Qwen2.5-Coder-14B

## Overview

This agent automatically generates a discriminating Verilog testbench from:
- A **natural language specification** describing RTL behavior
- A **folder of 31 RTL implementations** (exactly one is correct)

The generated testbench:
- ✅ **PASSES** for the single correct implementation
- ❌ **FAILS** for all 30 incorrect implementations

---

## Brain

[Qwen/Qwen2.5-Coder-14B-Instruct](https://huggingface.co/Qwen/Qwen2.5-Coder-14B-Instruct)
accessed via the Hugging Face Inference API.

---

## Setup

### 1. Install dependencies

```bash
pip install huggingface_hub
```

`iverilog` and `vvp` must also be installed:
```bash
# Ubuntu/Debian
sudo apt install iverilog
```

### 2. Set your HuggingFace token

The model requires a HF account with access to the model.

```bash
export HF_TOKEN=hf_your_token_here
```

---

## File Structure

```
verification_agent/
├── agent.py        ← main agent (generate_testbench entry point)
└── README.md
```

---

## Usage

### As a library (hackathon interface)

```python
from agent import generate_testbench

spec = """
Module: seq_detector
Detects the binary sequence "0011" in a serial input stream.
Inputs: clk, reset (sync active-high), data_in
Output: detected (asserted high for one cycle when 0011 is detected)
"""

tb = generate_testbench(spec, "/path/to/rtl/folder")
print(tb)
```

### From the command line

```bash
python agent.py spec.txt /path/to/rtl/
```

This prints the testbench and saves it to `generated_tb.v`.

---

## How It Works

```
spec.txt + rtl_dir
        │
        ▼
  Extract module signature from RTL[0]
        │
        ▼
  LLM (Qwen2.5-Coder-14B) → initial testbench
        │
        ▼
  ┌─────────────────────────────────┐
  │  Evaluate TB against all 31 RTL │
  │  using iverilog + vvp           │
  └─────────────────────────────────┘
        │
   exactly 1 passes? ──yes──► return TB
        │no
        ▼
  Build feedback prompt
  (which passed, which failed, stdout/stderr)
        │
        ▼
  LLM (Qwen) → refined testbench
        │
   repeat up to 3 iterations
        │
        ▼
  Return best testbench found
```

### Testbench contract enforced by the prompt

The LLM is instructed to always produce testbenches that:
1. Print `ALL TESTS PASSED` (exact string) when all assertions hold
2. Print `FAIL: <reason>` and call `$finish` on first mismatch
3. Use only Verilog-2005 (no SystemVerilog) for `iverilog` compatibility
4. Cover corner cases, edge values, and all behaviors in the spec

The evaluation loop in `evaluate_testbench()` checks for the `ALL TESTS PASSED` 
string in the simulator output to decide pass/fail per RTL.

---

## Integration with the Hackathon Harness

Replace `test_harness/agent.py` with this file (or import from it):

```python
# test_harness/agent.py
from verification_agent.agent import generate_testbench  # adjust path

# generate_testbench(spec: str, rtl_dir: str) -> str
```

The function signature matches the hackathon interface exactly.

---

## Configuration (top of agent.py)

| Variable    | Default | Description                          |
|-------------|---------|--------------------------------------|
| `MAX_ITER`  | 3       | Max refinement loops                 |
| `TIMEOUT`   | 30      | Seconds per iverilog simulation      |
| `MAX_TOKENS`| 2048    | LLM output token budget              |

---

## Notes

- Execution typically finishes in **2–4 minutes** for 31 RTL files
  (well within the 5-minute hackathon limit).
- If `HF_TOKEN` is not set, the client will attempt anonymous access
  (rate-limited and may not work for gated models).
- The agent selects the "best" testbench seen across iterations
  if perfect discriminability (exactly 1 passing) is never reached.
