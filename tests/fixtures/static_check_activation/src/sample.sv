/// @file sample.sv
/// @brief Minimal SystemVerilog activation fixture.
module sample (
    input  logic       clk,
    input  logic       rst_n,
    output logic [7:0] count
);
    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            count <= '0;
        end else begin
            count <= count + 8'h01; // @satisfies SRS-832
        end
    end
endmodule
