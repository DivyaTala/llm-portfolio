// counter_4bit_tb.sv

`timescale 1ns / 1ps

module counter_4bit_tb;
    reg clk;
    reg rst_n;
    reg enable;
    reg up_down;
    reg load;
    reg [3:0] load_val;
    wire [3:0] count;
    wire overflow;

    // Instantiate the DUT
    counter_4bit uut (
        .clk(clk),
        .rst_n(rst_n),
        .enable(enable),
        .up_down(up_down),
        .load(load),
        .load_val(load_val),
        .count(count),
        .overflow(overflow)
    );

    // Clock generation
    initial begin
        clk = 0;
        forever #5 clk = ~clk; // 10 ns period
    end

    // Test sequence
    integer pass_count = 0;
    integer fail_count = 0;

    task check_output;
        input [3:0] expected_count;
        input expected_overflow;
        if (count == expected_count && overflow == expected_overflow) begin
            $display("PASS: count = %b, overflow = %b", count, overflow);
            pass_count++;
        end else begin
            $error("FAIL: Expected count = %b, got %b; Expected overflow = %b, got %b",
                   expected_count, count, expected_overflow, overflow);
            fail_count++;
        end
    endtask

    initial begin
        // Initial reset
        rst_n = 0;
        enable = 0;
        up_down = 0;
        load = 0;
        load_val = 4'b0000;
        #10; // Wait for one clock cycle
        rst_n = 1;
        #10;

        // Test count up
        enable = 1;
        up_down = 1;
        repeat (16) begin
            #10;
            check_output(count + 4'b0001, 0);
        end

        // Test overflow on wrap-around
        #10;
        check_output(4'b0000, 1);

        // Test count down
        up_down = 0;
        repeat (16) begin
            #10;
            check_output(count - 4'b0001, 0);
        end

        // Test underflow on wrap-around
        #10;
        check_output(4'b1111, 1);

        // Test load
        load = 1;
        load_val = 4'b1010;
        #10;
        check_output(4'b1010, 0);
        load = 0;

        // Final summary
        $display("Test Summary: PASS = %0d, FAIL = %0d", pass_count, fail_count);
        $finish;
    end
endmodule