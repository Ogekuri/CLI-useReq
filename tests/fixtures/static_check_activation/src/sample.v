/// @file sample.v
/// @brief Minimal Verilog-2001 activation fixture.
module sample (
    input  wire clk,
    input  wire rst_n,
    output reg  q
);
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            q <= 1'b0;
        end else begin
            q <= 1'b1; // @satisfies SRS-831
        end
    end
endmodule
