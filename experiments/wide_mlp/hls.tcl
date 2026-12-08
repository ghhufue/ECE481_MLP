set root [file normalize [file dirname [info script]]]
set flags "$::env(WIDE_FLAGS) -I$root/source"
cd $root/build
# The existing Vivado and BSP scripts look for the project at this path.
open_project -reset hls_B0
set_top mlp
add_files $root/source/$::env(WIDE_KERNEL) -cflags $flags
add_files -tb $root/source/test.cpp -cflags $flags
open_solution -reset solution1 -flow_target vivado
set_part xc7z020clg400-1
create_clock -period 10 -name default
config_compile -pipeline_loops 0
config_rtl -reset all
csim_design
csynth_design
cosim_design -rtl verilog
export_design -format ip_catalog -output $root/release/mlp_ip.zip
exit
