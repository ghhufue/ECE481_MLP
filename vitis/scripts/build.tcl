set root [file normalize [file join [file dirname [info script]] ../..]]
setws $root/build/vitis
if {![file exists $root/build/vitis/mlp_app]} {
 app create -name mlp_app -hw $root/release/mlp.xsa -proc ps7_cortexa9_0 -os standalone -lang C -template {Empty Application(C)}
}
importsources -name mlp_app -path $root/vitis/src
importsources -name mlp_app -path $root/common
app config -name mlp_app compiler-optimization {Optimize more (-O2)}
platform generate
app build -name mlp_app
set elf $root/build/vitis/mlp_app/Debug/mlp_app.elf
if {![file exists $elf]} {error "ELF absent"}
file copy -force $elf $root/release/mlp.elf
exit

