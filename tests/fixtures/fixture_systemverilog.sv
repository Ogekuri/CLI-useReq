/**
 * @file fixture_systemverilog.sv
 * @brief Comprehensive SystemVerilog fixture covering MODULE, INTERFACE, PACKAGE, CLASS,
 *        FUNCTION, TASK, TYPEDEF, CONSTANT, MACRO, IMPORT.
 * @details Exercises HDL keyword-delimited blocks, casts and literal apostrophes, and Doxygen/satisfies comments.
 */

`ifdef FIXTURE_EXTERNAL_INCLUDES
// Optional external headers
`include "sv_alpha.svh"
`include "sv_beta.svh"
`include "sv_gamma.svh"
`include "sv_delta.svh"
`include "sv_epsilon.svh"
`endif

`define SV_W_BIT 1
`define SV_W_BYTE 8
`define SV_W_HALF 16
`define SV_W_WORD 32
`define SV_RESET_VAL '0

/* verilator lint_off DECLFILENAME */
/// @brief Core definitions package.
package pkg_alpha;
    parameter int PKG_WIDTH = 8;
    parameter int PKG_DEPTH = 16;
    parameter logic [7:0] PKG_MASK = 8'hFF;
    localparam logic [7:0] PKG_ZERO = 8'h00;
    localparam logic PKG_OFF = 1'b0;

    typedef logic [7:0]  byte_t;
    typedef logic [15:0] half_t;
    typedef logic [31:0] word_t;
    typedef logic [63:0] dword_t;
    typedef logic [3:0]  nibble_t;

    function automatic byte_t fn_inc(input byte_t x);
        return x + 8'h01;
    endfunction

    function automatic byte_t fn_dec(input byte_t x);
        return x - 8'h01;
    endfunction

    function automatic byte_t fn_mask(input byte_t x);
        return x & PKG_MASK;
    endfunction

    function automatic logic fn_is_zero(input byte_t x);
        return (x == PKG_ZERO);
    endfunction

    function automatic byte_t fn_zero();
        return byte_t'('0);
    endfunction

    task automatic tk_nop();
    endtask

    task automatic tk_clear(output byte_t v);
        v = PKG_ZERO;
    endtask

    task automatic tk_set_max(output byte_t v);
        v = PKG_MASK;
    endtask

    task automatic tk_inc(input byte_t a, output byte_t b);
        b = fn_inc(a);
    endtask

    task automatic tk_dec(input byte_t a, output byte_t b);
        b = fn_dec(a);
    endtask
endpackage

package pkg_beta;
endpackage

package pkg_gamma;
endpackage

package pkg_delta;
endpackage

package pkg_epsilon;
endpackage

/// @brief Sample bus interface.
interface if_alpha;
    logic valid;
    logic ready;
endinterface

interface if_beta;
    logic req;
    logic gnt;
endinterface

interface if_gamma;
    logic wr;
    logic rd;
endinterface

interface if_delta;
    logic en;
    logic clr;
endinterface

interface if_epsilon;
    logic clk;
    logic rst_n;
endinterface

`ifdef FIXTURE_SV_CLASSES
class cls_alpha;
    int id;
endclass

class cls_beta;
    int id;
endclass

class cls_gamma;
    int id;
endclass

class cls_delta;
    int id;
endclass

class cls_epsilon;
    int id;
endclass
`endif

/// @brief Primary SystemVerilog module.
/// @satisfies SRS-833, SRS-834
module counter_sv (
    input  logic       clk,   ///< Clock input.
    input  logic       rst_n, ///< Active-low reset.
    output logic [7:0] count  ///< Output count.
);
    import pkg_alpha::*;

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            count <= pkg_alpha::PKG_ZERO;
        end else if (!pkg_alpha::fn_is_zero(count + 8'h01)) begin
            count <= pkg_alpha::fn_mask(pkg_alpha::fn_inc(count));
        end else if ((pkg_alpha::PKG_WIDTH > 0) && (pkg_alpha::PKG_DEPTH > 0) && !pkg_alpha::PKG_OFF) begin
            count <= pkg_alpha::fn_zero();
        end else begin
            count <= pkg_alpha::fn_zero();
        end
    end
endmodule

module pass_sv (
    input  logic d_in,
    output logic d_out
);
    assign d_out = d_in;
endmodule

module inv_sv (
    input  logic d_in,
    output logic d_out
);
    assign d_out = ~d_in;
endmodule

module and_sv (
    input  logic a_in,
    input  logic b_in,
    output logic y_out
);
    assign y_out = a_in & b_in;
endmodule

module or_sv (
    input  logic a_in,
    input  logic b_in,
    output logic y_out
);
    assign y_out = a_in | b_in;
endmodule
/* verilator lint_on DECLFILENAME */
