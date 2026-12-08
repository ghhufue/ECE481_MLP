if {[catch {
set root [file normalize [file join [file dirname [info script]] ..]]
set bundle [file join $root release formal B0]
if {[llength $argv]} {set bundle [lindex $argv 0]}
foreach f {mlp.bit mlp.elf ps7_init.tcl} {
 if {![file exists $bundle/$f]} {error "Missing release/$f"}
}
connect -url tcp:127.0.0.1:3121
puts [targets]
targets -set -nocase -filter {name =~ "ARM*#0"}
catch {stop}
rst -system
after 1000
targets -set -filter {name =~ "xc7z020"}
fpga -file $bundle/mlp.bit
targets -set -nocase -filter {name =~ "ARM*#0"}
source $bundle/ps7_init.tcl
ps7_init
ps7_post_config
rst -processor
dow $bundle/mlp.elf
con
puts "MLP ELF started; validate UART and DDR on actual board."


} result options]} {
 puts stderr $result
 puts stderr [dict get $options -errorinfo]
 exit 1
}
exit 0
