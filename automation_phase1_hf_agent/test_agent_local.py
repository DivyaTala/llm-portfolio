"""
test_agent_local.py
-------------------
Validates the agent pipeline locally WITHOUT a real HF token.
Uses a mock LLM that returns a hand-crafted testbench for a simple
4-bit adder so you can verify the iverilog simulation loop works.

Usage:
  python test_agent_local.py
"""

import os, tempfile, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))

# ── Create a tiny RTL sandbox ──────────────────────────────────────────────────
CORRECT_RTL = """\
module adder4(
    input  [3:0] A,
    input  [3:0] B,
    output [3:0] SUM,
    output       COUT
);
    assign {COUT, SUM} = A + B;
endmodule
"""

BUGGY_RTL = """\
module adder4(
    input  [3:0] A,
    input  [3:0] B,
    output [3:0] SUM,
    output       COUT
);
    assign {COUT, SUM} = A - B;   // bug: subtraction instead of addition
endmodule
"""

MOCK_TB = """\
`timescale 1ns/1ps
module tb;
    reg  [3:0] A, B;
    wire [3:0] SUM;
    wire       COUT;

    adder4 dut(.A(A),.B(B),.SUM(SUM),.COUT(COUT));

    task check;
        input [3:0] a, b;
        input [4:0] expected;
        begin
            A = a; B = b; #10;
            if ({COUT,SUM} !== expected) begin
                $display("FAIL: A=%0d B=%0d expected=%0d got=%0d",
                          a, b, expected, {COUT,SUM});
                $finish;
            end
        end
    endtask

    initial begin
        check(4'd0,  4'd0,  5'd0);
        check(4'd5,  4'd3,  5'd8);
        check(4'd15, 4'd1,  5'd16);
        check(4'd7,  4'd8,  5'd15);
        check(4'd15, 4'd15, 5'd30);
        $display("ALL TESTS PASSED");
        $finish;
    end
endmodule
"""

# ── Monkey-patch call_llm to return the mock TB ────────────────────────────────
import agent as ag

def mock_call_llm(client, system_prompt, user_prompt):
    return f"```verilog\n{MOCK_TB}\n```"

ag.call_llm = mock_call_llm

# Also mock get_client so we don't need a token
ag.get_client = lambda: None

# ── Build temp RTL directory ───────────────────────────────────────────────────
def run_test():
    with tempfile.TemporaryDirectory() as rtl_dir:
        # Write 1 correct + 5 buggy RTL files
        with open(os.path.join(rtl_dir, "adder4_correct.v"), "w") as f:
            f.write(CORRECT_RTL)
        for i in range(5):
            with open(os.path.join(rtl_dir, f"adder4_buggy_{i}.v"), "w") as f:
                f.write(BUGGY_RTL)

        spec = "Design a 4-bit adder. Inputs: A[3:0], B[3:0]. Outputs: SUM[3:0], COUT."
        print("[test] Calling generate_testbench()...")
        tb = ag.generate_testbench(spec, rtl_dir)

        print("\n[test] Generated testbench:\n")
        print(tb)

        # Manually verify discrimination
        rtl_files = ag.list_rtl_files(rtl_dir)
        ev = ag.evaluate_testbench(tb, rtl_files)
        print(f"\n[test] Pass list ({len(ev['pass_list'])}):")
        for f in ev['pass_list']:
            print(f"  PASS: {os.path.basename(f)}")
        print(f"[test] Fail list ({len(ev['fail_list'])}):")
        for f in ev['fail_list']:
            print(f"  FAIL: {os.path.basename(f)}")

        assert len(ev['pass_list']) == 1, \
            f"Expected exactly 1 passing RTL, got {len(ev['pass_list'])}"
        assert "correct" in ev['pass_list'][0], \
            f"Wrong RTL passed: {ev['pass_list'][0]}"

        print("\n✅ Test PASSED: agent correctly discriminated the correct RTL.")

if __name__ == "__main__":
    run_test()
