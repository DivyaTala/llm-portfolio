// counter_tb.sv

`timescale 1ns / 1ps

module counter_tb;

    // Parameters
    parameter int MAX_VALUE = 10;
    parameter int MIN_VALUE = 0;

    // Inputs
    logic clk;
    logic rst;
    logic reinit;
    logic incr_valid;
    logic decr_valid;
    logic [2:0] incr; // Max value is 3, so 3 bits are sufficient
    logic [2:0] decr; // Max value is 3, so 3 bits are sufficient
    logic [3:0] initial_value;

    // Outputs
    logic [3:0] value;
    logic [3:0] value_next;

    // Instantiate the DUT
    counter uut (
        .clk(clk),
        .rst(rst),
        .reinit(reinit),
        .incr_valid(incr_valid),
        .decr_valid(decr_valid),
        .incr(incr),
        .decr(decr),
        .initial_value(initial_value),
        .value(value),
        .value_next(value_next)
    );

    // Clock generation
    initial begin
        clk = 0;
        forever #5 clk = ~clk; // 10ns period, 5ns high and 5ns low
    end

    // Test variables
    int pass_count = 0;
    int fail_count = 0;

    // Task to drive inputs and check outputs
    task automatic test_case(
        input logic rst_val,
        input logic reinit_val,
        input logic incr_valid_val,
        input logic decr_valid_val,
        input logic [2:0] incr_val,
        input logic [2:0] decr_val,
        input logic [3:0] initial_value_val,
        input logic [3:0] expected_value_next
    );
        // Drive inputs
        rst = rst_val;
        reinit = reinit_val;
        incr_valid = incr_valid_val;
        decr_valid = decr_valid_val;
        incr = incr_val;
        decr = decr_val;
        initial_value = initial_value_val;

        // Wait for one clock cycle to observe the output
        @(posedge clk);

        // Check value_next
        if (value_next == expected_value_next) begin
            $display("PASS: Expected value_next = %0d, got %0d", expected_value_next, value_next);
            pass_count++;
        end else begin
            $error("FAIL: Expected value_next = %0d, but got %0d", expected_value_next, value_next);
            fail_count++;
        end
    endtask

    // Test sequence
    initial begin
        // Initial reset
        test_case(1'b1, 1'b0, 1'b0, 1'b0, 3'd0, 3'd0, 4'd5, 4'd0);

        // Reinitialize with a new value
        test_case(1'b0, 1'b1, 1'b0, 1'b0, 3'd0, 3'd0, 4'd7, 4'd7);

        // Increment by 2
        test_case(1'b0, 1'b0, 1'b1, 1'b0, 3'd2, 3'd0, 4'd0, 4'd2);

        // Decrement by 1
        test_case(1'b0, 1'b0, 1'b0, 1'b1, 3'd0, 3'd1, 4'd0, 4'd1);

        // Increment and decrement simultaneously (net change of +1)
        test_case(1'b0, 1'b0, 1'b1, 1'b1, 3'd2, 3'd1, 4'd0, 4'd1);

        // Overflow test
        test_case(1'b0, 1'b0, 1'b1, 1'b0, 3'd5, 3'd0, 4'd6, 4'd1); // 6 + 5 = 11 -> wraps to 1

        // Underflow test
        test_case(1'b0, 1'b0, 1'b0, 1'b1, 3'd0, 3'd5, 4'd2, 4'd7); // 2 - 5 = -3 -> wraps to 7

        // Summary
        $display("Test Summary: PASS = %0d, FAIL = %0d", pass_count, fail_count);

        // End simulation
        $finish;
    end

endmodule