"""MCP server: lets an AI assistant simulate SystemVerilog with Icarus Verilog.

Tools
  check_toolchain()                     -> is iverilog/vvp installed?
  run_simulation(dut_code, tb_code, top) -> compile + run, returns PASS/FAIL + log
Resource
  guide://testbench-rules               -> house rules the AI should follow
Prompt
  write_testbench(spec)                 -> prompt template for writing a testbench

Run:  python server.py        (stdio transport, for Claude Desktop / Claude Code)
"""
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from mcp.server.mcpserver import MCPServer

mcp = MCPServer("sv-sim")

TIMEOUT_S = 20            # kill runaway simulations
MAX_LOG_CHARS = 4000      # keep tool output small for the model
MAX_CODE_CHARS = 200_000  # refuse absurdly large inputs


def _tool(name: str) -> str | None:
    return shutil.which(name)


@mcp.tool()
def check_toolchain() -> str:
    """Report whether Icarus Verilog (iverilog, vvp) is available on this machine."""
    iv, vvp = _tool("iverilog"), _tool("vvp")
    return f"iverilog: {iv or 'NOT FOUND'}\nvvp: {vvp or 'NOT FOUND'}"


@mcp.tool()
def run_simulation(dut_code: str, tb_code: str, top: str = "tb") -> str:
    """Compile a design and its testbench with iverilog and run it.

    Args:
        dut_code: SystemVerilog/Verilog source of the design under test.
        tb_code: Source of the self-checking testbench. It should print the word
            FAIL (or $error) on any mismatch and end with $finish.
        top: Name of the testbench's top module (default "tb").

    Returns a verdict line (PASS, FAIL, COMPILE_ERROR or TIMEOUT) followed by the log.
    """
    if not (_tool("iverilog") and _tool("vvp")):
        return "ERROR: iverilog/vvp not found on PATH. Install Icarus Verilog."
    if len(dut_code) > MAX_CODE_CHARS or len(tb_code) > MAX_CODE_CHARS:
        return "ERROR: source too large."
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_$]*", top):
        return "ERROR: 'top' must be a valid module name."

    with tempfile.TemporaryDirectory() as d:        # isolated scratch dir per call
        work = Path(d)
        (work / "dut.sv").write_text(dut_code, encoding="utf-8")
        (work / "tb.sv").write_text(tb_code, encoding="utf-8")
        try:
            c = subprocess.run(
                ["iverilog", "-g2012", "-s", top, "-o", "sim.vvp", "dut.sv", "tb.sv"],
                cwd=work, capture_output=True, text=True, timeout=TIMEOUT_S)
            if c.returncode != 0:
                return "COMPILE_ERROR\n" + (c.stdout + c.stderr)[:MAX_LOG_CHARS]
            r = subprocess.run(["vvp", "sim.vvp"], cwd=work, capture_output=True,
                               text=True, timeout=TIMEOUT_S)
        except subprocess.TimeoutExpired:
            return f"TIMEOUT after {TIMEOUT_S}s (missing $finish or infinite loop?)"

    log = (r.stdout + r.stderr)
    failed = r.returncode != 0 or re.search(r"\b(FAIL|ERROR)\b", log, re.I)
    verdict = "FAIL" if failed else "PASS"
    return f"{verdict}\n{log[:MAX_LOG_CHARS]}"


@mcp.resource("guide://testbench-rules")
def testbench_rules() -> str:
    """Rules a generated testbench should follow."""
    return (
        "1. Use explicit named port connections.\n"
        "2. Drive every input and check every output.\n"
        "3. Print FAIL with the expected and actual values on any mismatch.\n"
        "4. Print PASS only if no check failed, then call $finish.\n"
        "5. Add a timeout so the simulation always ends.\n"
    )


@mcp.prompt()
def write_testbench(spec: str) -> str:
    """Prompt template: write a self-checking testbench, then verify it with run_simulation."""
    return (
        "Write a self-checking SystemVerilog testbench for this spec. Follow the "
        "guide://testbench-rules resource. Then call run_simulation with the design "
        "and your testbench, read the result, and fix the testbench until it is correct.\n\n"
        f"Spec:\n{spec}"
    )


if __name__ == "__main__":
    mcp.run()
