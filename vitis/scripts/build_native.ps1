$ErrorActionPreference='Stop'
$root=Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$work=$root
$bsp="$work/build/bsp_native"
& 'D:/Xilinx/Vitis/2022.1/bin/xsct.bat' "$work/vitis/scripts/generate_bsp.tcl"
if ($LASTEXITCODE) {throw 'BSP generation failed'}
$gcc='D:/Xilinx/Vitis/2022.1/gnu/aarch32/nt/gcc-arm-none-eabi/bin'
$env:PATH="$gcc;D:/Xilinx/Vitis/2022.1/gnuwin/bin;"+$env:PATH
$env:RDI_PLATFORM='win64'
Push-Location $bsp
try { & 'D:/Xilinx/Vitis/2022.1/gnuwin/bin/make.exe' all; if ($LASTEXITCODE) {throw 'BSP make failed'} } finally {Pop-Location}
$app="$work/vitis/linker"
& "$gcc/arm-none-eabi-gcc.exe" -mcpu=cortex-a9 -mfpu=vfpv3 -mfloat-abi=hard -O2 -g -std=gnu99 -Wall -Wextra "-I$bsp/ps7_cortexa9_0/include" "-I$work/common" "-T$app/lscript.ld" "-specs=$app/Xilinx.spec" "-L$bsp/ps7_cortexa9_0/lib" "-Wl,-Map=$work/release/mlp.map" -o "$work/release/mlp.elf" "$work/vitis/src/main.c" '-Wl,--start-group,-lxil,-lgcc,-lc,--end-group'
if ($LASTEXITCODE) {throw 'ARM link failed'}
& "$gcc/arm-none-eabi-size.exe" "$work/release/mlp.elf"
& "$gcc/arm-none-eabi-readelf.exe" -h "$work/release/mlp.elf"



