set root [file normalize [file join [file dirname [info script]] ../..]]
if {[catch {
 hsi::open_hw_design $root/release/mlp.xsa
 hsi::set_repo_path $root/build/hls_B0/solution1/impl/ip
 hsi::create_sw_design mlp_bsp -proc ps7_cortexa9_0 -os standalone
 hsi::set_property CONFIG.stdin ps7_uart_0 [hsi::get_os]
 hsi::set_property CONFIG.stdout ps7_uart_0 [hsi::get_os]
 hsi::generate_bsp -dir $root/build/bsp_native
} result options]} {
 puts stderr $result
 puts stderr [dict get $options -errorinfo]
 exit 1
}
exit 0
