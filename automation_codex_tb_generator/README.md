\# Codex Verilog Testbench Generator



This project turns a Markdown design spec into a Verilog/SystemVerilog testbench by calling \*\*Codex CLI\*\* from Python.



\## What you need

\- Windows 10/11

\- Node.js installed (`node -v` should work)

\- Codex CLI installed (`codex --version` should work)

\- Git installed (`git --version` should work)

\- A ChatGPT/Codex sign-in or API key, depending on your setup



\## One-time Windows setup

1\. Install the Codex CLI:

&#x20;  ```powershell

&#x20;  npm install -g @openai/codex

&#x20;  ```

2\. In Codex, choose the recommended native Windows sandbox when prompted.

3\. For this repo, keep the project-level Codex config in `.codex/config.toml`.



\## Recommended repo setup

Create a Git repository for your spec and generated artifacts:

```powershell

git init

```



Codex non-interactive mode (`codex exec`) requires a Git repository.



\## How to run

```powershell

python .\\generate\_testbench.py --spec .\\specs\\my\_spec.md --outdir .\\generated --tb-name my\_tb --top-module my\_dut

```



The script will:

\- copy the spec into a temporary Codex workspace

\- initialize a Git repo there if needed

\- call `codex exec --full-auto`

\- ask Codex to write the testbench

\- copy the resulting files into `--outdir`



\## Output

Expected files:

\- `generated/<tb\_name>.sv` or `generated/<tb\_name>.v`

\- `generated/README\_TESTBENCH.md`



\## Example prompt used for Codex

The prompt tells Codex to:

\- read the Markdown spec

\- infer the DUT interface and behavior

\- write a self-contained testbench

\- keep assumptions explicit

\- avoid changing the spec



\## Notes

\- By default, the project config uses the preferred native Windows sandbox.

\- If your environment cannot run the elevated sandbox, change `.codex/config.toml` to `unelevated`.



