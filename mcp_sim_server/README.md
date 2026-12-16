# sv-sim: an MCP server for SystemVerilog simulation

An MCP (Model Context Protocol) server that lets an AI assistant check its own hardware code. The assistant sends a design and a testbench, the server compiles and runs them with Icarus Verilog, and the verdict comes back as PASS, FAIL, COMPILE_ERROR or TIMEOUT with the log. This closes the loop used in my testbench-generation agents: write, simulate, read the result, fix.

| Piece | What it does |
|---|---|
| tool `run_simulation(dut_code, tb_code, top)` | Compiles and runs in a throwaway temp folder with a 20 s timeout and a capped log |
| tool `check_toolchain()` | Reports whether `iverilog` and `vvp` are installed |
| resource `guide://testbench-rules` | Shared instructions the assistant should follow |
| prompt `write_testbench(spec)` | Reusable template: write a testbench, verify it, fix it |

## Run
```
pip install -r requirements.txt
python test_client.py     # starts the server over stdio and calls each tool
```
Needs Icarus Verilog (`iverilog`, `vvp`) on your PATH.

## Connect to Claude Code
```
claude mcp add sv-sim -- python /full/path/to/server.py
```
Claude Desktop: add the same command under `mcpServers` in `claude_desktop_config.json`.

## Design notes
- The model never gets a file path or a shell. It sends source text only, so it cannot read or run anything else on the machine.
- Inputs are size-limited and the module name is validated.
- Output is truncated so a noisy log does not flood the model's context.
- Limits: a testbench that never prints FAIL will pass, so the verdict is only as good as the testbench's checks.
