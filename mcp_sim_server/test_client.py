"""Starts server.py over stdio and calls its tools, the way an AI app would."""
import asyncio, sys
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

DUT = "module inv(input a, output y); assign y = ~a; endmodule\n"
TB_OK = """module tb; reg a; wire y;
inv u(.a(a), .y(y));
initial begin a=0; #1; if (y!==1) $display("FAIL a=0"); a=1; #1; if (y!==0) $display("FAIL a=1"); $display("done"); $finish; end
endmodule"""
DUT_BAD = "module inv(input a, output y); assign y = a; endmodule\n"

def text(res): return res.content[0].text

async def main():
    params = StdioServerParameters(command=sys.executable,
                                   args=[str(Path(__file__).with_name("server.py"))])
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            print("tools:", [t.name for t in (await s.list_tools()).tools])
            print(text(await s.call_tool("check_toolchain", {})))
            for label, dut in (("good design", DUT), ("buggy design", DUT_BAD)):
                out = text(await s.call_tool("run_simulation", {"dut_code": dut, "tb_code": TB_OK}))
                print(f"[{label}] ->", out.splitlines()[0])
            out = text(await s.call_tool("run_simulation", {"dut_code": "module inv(", "tb_code": TB_OK}))
            print("[syntax error] ->", out.splitlines()[0])
asyncio.run(main())
