set root [file normalize [file join [file dirname [info script]] ../..]]
cd $root
set name B0
set opt 0
if {[info exists ::env(MLP_VARIANT)]} {set name $::env(MLP_VARIANT)}
if {[info exists ::env(MLP_OPT)]} {set opt $::env(MLP_OPT)}
cd $root/build
open_project -reset hls_$name
set_top mlp
add_files "$root/hls/src/mlp.cpp" -cflags "-DMLP_OPT=$opt"
add_files -tb "$root/hls/tb/test.cpp"
open_solution -reset solution1 -flow_target vivado
set_part xc7z020clg400-1
create_clock -period 10 -name default
config_compile -pipeline_loops 0
config_rtl -reset all
csim_design
csynth_design
cosim_design -rtl verilog
export_design -format ip_catalog -output "$root/release/mlp_$name.zip"
exit


