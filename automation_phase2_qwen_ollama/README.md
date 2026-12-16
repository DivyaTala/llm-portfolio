# Verilog Testbench Agent

Local AI agent that reads a design spec and writes a complete SystemVerilog testbench.
Runs **100% offline** using Qwen2.5-Coder-14B-Instruct via Ollama — no API keys, no cloud.

---

## Hardware Requirements

| Setup         | Minimum RAM | Recommended       |
|---------------|-------------|-------------------|
| CPU-only      | 16 GB       | 32 GB             |
| GPU (NVIDIA)  | 8 GB VRAM   | 12 GB VRAM (RTX 3080+) |
| GPU (Apple M-series) | 16 GB unified | 32 GB unified |

> The 4-bit quantized model (q4_K_M) is ~9 GB on disk.
> GPU inference is ~10× faster than CPU.

---

## Setup (One Time)

### 1. Install Ollama

**macOS / Linux:**
```bash
curl -fsSL https://ollama.com/install.sh | sh
```

**Windows:**
Download and run the installer from https://ollama.com/download

### 2. Pull the model

```bash
ollama pull qwen2.5-coder:14b
```

Verify it downloaded:
```bash
ollama list
```

### 3. Clone / copy this project

```bash
# Copy the three files into a folder, or clone your repo:
mkdir verilog_tb_agent && cd verilog_tb_agent
# place agent.py, example_spec.md, requirements.txt here
```

### 4. Create a Python virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

---

## Usage

### Start Ollama (if not already running)

```bash
ollama serve   # runs in background on http://localhost:11434
```

### Run the agent

```bash
# Basic — output goes to <spec_stem>_tb.sv automatically
python agent.py example_spec.md

# Specify output file
python agent.py my_design_spec.txt -o my_design_tb.sv

# Use a different model tag
python agent.py my_spec.md --model qwen2.5-coder:7b
```

### Example end-to-end

```bash
python agent.py example_spec.md
# [agent] Loaded spec: example_spec.md  (874 chars)
# [agent] Generating testbench .......... done.
# [agent] Testbench written to: example_spec_tb.sv
```

---

## Spec File Format

Write your spec in plain `.txt` or `.md`. Include:

- **Module name** — the agent uses this for the testbench module name
- **Port table** — direction, width, description for every port
- **Functional description** — state machine behavior, timing, resets
- **Clock period / timing constraints** — so the agent sets `timescale` correctly

See `example_spec.md` for a reference.

---

## Output

A single `.sv` file containing:
- `` `timescale `` directive
- DUT instantiation with named port connections
- Clock generator task
- Reset sequence
- Stimulus tasks covering all described behaviors
- Self-checking assertions using `$error` / `$display`
- Final PASS / FAIL summary
- `$finish`

---

## Troubleshooting

| Error | Fix |
|-------|-----|
| `Ollama is not running` | Run `ollama serve` in a separate terminal |
| `Model not found` | Run `ollama pull qwen2.5-coder:14b` |
| Slow inference | Normal on CPU; a GPU will be 10–20× faster |
| Output has prose / markdown | The `strip_markdown_fences()` function in `agent.py` handles this automatically |
| Compilation errors in generated TB | Add more detail to your spec (port widths, reset polarity, timing) |

---

## Project Structure

```
verilog_tb_agent/
├── agent.py           # Main agent script
├── example_spec.md    # Sample design spec (4-bit counter)
├── requirements.txt   # Python deps (just 'requests')
└── README.md          # This file
```
