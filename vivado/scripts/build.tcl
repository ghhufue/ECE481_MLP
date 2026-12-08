set root [file normalize [file join [file dirname [info script]] ../..]]
cd $root
create_project mlp build/vivado -part xc7z020clg400-1 -force
set_property ip_repo_paths [list $root/build/hls_B0/solution1/impl/ip] [current_project]
update_ip_catalog
create_bd_design mlp_system
create_bd_cell -type ip -vlnv xilinx.com:ip:processing_system7:5.5 ps7
source vivado/scripts/ps_config.tcl
set_property -dict [list CONFIG.PCW_FPGA0_PERIPHERAL_FREQMHZ {100} CONFIG.PCW_USE_M_AXI_GP0 {1}] [get_bd_cells ps7]
apply_bd_automation -rule xilinx.com:bd_rule:processing_system7 -config {make_external "FIXED_IO, DDR" apply_board_preset "0" Master "Disable" Slave "Disable"} [get_bd_cells ps7]
create_bd_cell -type ip -vlnv xilinx.com:hls:mlp:1.0 mlp_0
apply_bd_automation -rule xilinx.com:bd_rule:axi4 -config {Master "/ps7/M_AXI_GP0" Clk_master "/ps7/FCLK_CLK0 (100 MHz)" Clk_slave "/ps7/FCLK_CLK0 (100 MHz)" Clk_xbar "/ps7/FCLK_CLK0 (100 MHz)"} [get_bd_intf_pins mlp_0/s_axi_CTRL]
assign_bd_address
validate_bd_design
save_bd_design
write_bd_tcl -force results/B0/block_design.tcl
generate_target all [get_files mlp_system.bd]
make_wrapper -files [get_files mlp_system.bd] -top
add_files -norecurse build/vivado/mlp.gen/sources_1/bd/mlp_system/hdl/mlp_system_wrapper.v
set_property top mlp_system_wrapper [current_fileset]
launch_runs synth_1 -jobs 4
wait_on_run synth_1
if {[get_property PROGRESS [get_runs synth_1]] ne "100%"} {error "Synthesis failed"}
launch_runs impl_1 -to_step write_bitstream -jobs 4
wait_on_run impl_1
if {[get_property PROGRESS [get_runs impl_1]] ne "100%"} {error "Implementation failed"}
open_run impl_1
report_timing_summary -file results/B0/timing_summary.rpt
report_utilization -file results/B0/utilization.rpt
report_drc -file results/B0/drc.rpt
if {[get_property SLACK [get_timing_paths -delay_type max -max_paths 1]] < 0} {error "Setup timing failed"}
if {[get_property SLACK [get_timing_paths -delay_type min -max_paths 1]] < 0} {error "Hold timing failed"}
write_hw_platform -fixed -include_bit -force -file release/mlp.xsa
file copy -force build/vivado/mlp.runs/impl_1/mlp_system_wrapper.bit release/mlp.bit
exit
