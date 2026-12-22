/**
 * @file fixture_verilog.v
 * @brief Comprehensive Verilog-2001 fixture covering MODULE, FUNCTION, TASK, CONSTANT, MACRO, IMPORT.
 * @details Exercises HDL keyword-delimited blocks, numeric literal apostrophes, and Doxygen/satisfies comments.
 */

`ifdef FIXTURE_EXTERNAL_INCLUDES
// Optional external headers
`include "hdr_alpha.vh"
`include "hdr_beta.vh"
`include "hdr_gamma.vh"
`include "hdr_delta.vh"
`include "hdr_epsilon.vh"
`endif

`define WIDTH_ONE 1
`define WIDTH_BYTE 8
`define WIDTH_HALF 16
`define WIDTH_WORD 32
`define MASK_BYTE 8'hFF

/// @brief Primary counter module.
/// @satisfies SRS-833, SRS-834
module fixture_verilog (
    input  wire       clk,   ///< Clock input signal.
    input  wire       rst_n, ///< Active-low async reset.
    output reg  [7:0] count  ///< 8-bit counter output.
);
    parameter  WIDTH_P   = 8;
    parameter  RESET_VAL = 8'h00;
    parameter  STEP_VAL  = 8'h01;
    localparam MAX_VAL   = 8'hFF;
    localparam ZERO_BIT  = 1'b0;

    function [7:0] inc_val;
        input [7:0] x;
        begin
            inc_val = x + STEP_VAL;
        end
    endfunction

    function [7:0] dec_val;
        input [7:0] x;
        begin
            dec_val = x - STEP_VAL;
        end
    endfunction

    function [7:0] mask_byte;
        input [7:0] x;
        begin
            mask_byte = x & MAX_VAL;
        end
    endfunction

    function is_zero;
        input [7:0] x;
        begin
            is_zero = (x == RESET_VAL);
        end
    endfunction

    function [7:0] clamp_one;
        input [7:0] x;
        begin
            clamp_one = (x == RESET_VAL) ? {7'b0, ZERO_BIT} : x;
        end
    endfunction

    task reset_task;
        output [7:0] out_v;
        begin
            out_v = RESET_VAL;
        end
    endtask

    task set_max_task;
        output [7:0] out_v;
        begin
            out_v = MAX_VAL;
        end
    endtask

    task step_up_task;
        input  [7:0] in_v;
        output [7:0] out_v;
        begin
            out_v = inc_val(in_v);
        end
    endtask

    task step_down_task;
        input  [7:0] in_v;
        output [7:0] out_v;
        begin
            out_v = dec_val(in_v);
        end
    endtask

    task clear_flag_task;
        output out_flag;
        begin
            out_flag = ZERO_BIT;
        end
    endtask

    reg [7:0] next_count;
    reg       unused_flag;

    always @* begin
        next_count = mask_byte(clamp_one(inc_val(count)));
        if (is_zero(next_count)) begin
            reset_task(next_count);
        end
        if (1'b0) begin
            set_max_task(next_count);
            step_up_task(count, next_count);
            step_down_task(count, next_count);
            clear_flag_task(unused_flag);
        end else begin
            unused_flag = ZERO_BIT;
        end
    end

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            count <= RESET_VAL;
        end else if (unused_flag || (WIDTH_P > 0)) begin
            count <= next_count;
        end
    end
endmodule

/* verilator lint_off DECLFILENAME */
/// @brief Pass-through wire module.
module passthrough_v (
    input  wire d_in,
    output wire d_out
);
    assign d_out = d_in;
endmodule

/// @brief Inverter module.
module inverter_v (
    input  wire d_in,
    output wire d_out
);
    assign d_out = ~d_in;
endmodule

/// @brief AND gate module.
module and_gate_v (
    input  wire a_in,
    input  wire b_in,
    output wire y_out
);
    assign y_out = a_in & b_in;
endmodule

/// @brief OR gate module.
module or_gate_v (
    input  wire a_in,
    input  wire b_in,
    output wire y_out
);
    assign y_out = a_in | b_in;
endmodule
/* verilator lint_on DECLFILENAME */
