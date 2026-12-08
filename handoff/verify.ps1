param(
 [ValidateSet('Check','Demo','Full')][string]$Mode='Check',
 [string]$ToolBin='', [string]$Port='', [string]$Python='python'
)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
& $Python "$PSScriptRoot/verify_package.py"
if ($LASTEXITCODE) {throw 'Package verification failed'}
& $Python -c 'import serial; print(serial.__version__)'
if ($LASTEXITCODE) {throw 'Install handoff/requirements-board.txt using this Python interpreter'}
if (!$ToolBin) {
 $candidates=@()
 if ($env:XILINX_VITIS) {$candidates+=Join-Path $env:XILINX_VITIS 'bin'}
 $found=Get-Command xsct.bat -ErrorAction SilentlyContinue
 if ($found) {$candidates+=Split-Path $found.Source -Parent}
 $candidates+=@('C:/Xilinx/Vitis/2022.1/bin','D:/Xilinx/Vitis/2022.1/bin')
 foreach ($candidate in $candidates) {
  if ((Test-Path "$candidate/xsct.bat") -and (Test-Path "$candidate/hw_server.bat")) {$ToolBin=$candidate;break}
 }
}
if (!(Test-Path "$ToolBin/xsct.bat") -or !(Test-Path "$ToolBin/hw_server.bat")) {
 throw 'Supply -ToolBin <Vitis 2022.1 bin directory containing xsct.bat and hw_server.bat>'
}
Write-Output "Tool directory: $ToolBin"
if ($Mode -eq 'Check') {Write-Output 'CHECK PASS. No JTAG connection or download performed.';exit 0}
if (!$Port) {
 $detected=& $Python "$root/host/detect_board.py"
 if ($LASTEXITCODE) {throw 'UART detection failed; supply -Port COMx for this board'}
 $Port=($detected | Out-String).Trim()
}
$out=Join-Path $root ('results/peer/'+(Get-Date -Format 'yyyyMMdd_HHmmss_fff')+'_'+$Mode)
New-Item -ItemType Directory -Path $out | Out-Null
$tcp=New-Object Net.Sockets.TcpClient
try {$tcp.Connect('127.0.0.1',3121)} catch {
 Start-Process "$ToolBin/hw_server.bat" -WindowStyle Hidden
 Start-Sleep -Seconds 3
} finally {$tcp.Dispose()}
function Download-Bundle([string]$bundle,[string]$log) {
 & $Python -B "$PSScriptRoot/verify_release.py" $bundle
 if ($LASTEXITCODE) {throw 'Bundle hash mismatch'}
 & "$ToolBin/xsct.bat" "$root/demo/run_jtag.tcl" $bundle 2>&1 | Tee-Object $log
 if ($LASTEXITCODE) {throw "JTAG download failed; see $log"}
}
function Run-Uart([string]$bundle,[int]$batch,[int]$repeats,[string]$csv) {
 & $Python -B "$bundle/host/serial_client.py" --port $Port --batch-size $batch --repeat $repeats --out $csv 2>&1 | Tee-Object "$csv.console.log"
 if ($LASTEXITCODE) {throw "UART verification failed; see $csv.console.log"}
 & $Python "$root/host/summarize_board.py" $csv | Tee-Object "$csv.summary.log"
 if ($LASTEXITCODE) {throw 'Result summary failed'}
}
if ($Mode -eq 'Full') {
 foreach ($variant in @('B0','B1')) {
  $bundle="$root/release/formal/$variant"
  $dest=Join-Path $out $variant
  New-Item -ItemType Directory $dest | Out-Null
  Download-Bundle $bundle "$dest/jtag.log"
  foreach ($n in @(1,7,64)) {Run-Uart $bundle $n 10 "$dest/batch$n.csv"}
  Copy-Item "$bundle/manifest.json" "$dest/release_manifest.json"
 }
}
# Both board modes finish by replaying the final frozen B1 demo.
$bundle="$root/release/final/B1"
Download-Bundle $bundle "$out/frozen_jtag.log"
Run-Uart $bundle 64 1 "$out/demo.csv"
& $Python "$root/host/show_demo.py" "$out/demo.csv" | Tee-Object "$out/demo_display.log"
if ($LASTEXITCODE) {throw 'Official demo display verification failed'}
Copy-Item "$bundle/manifest.json" "$out/frozen_manifest.json"
@{mode=$Mode;port=$Port;tool_bin=$ToolBin;completed_at=(Get-Date).ToString('o');status='PASS';physical_power_cycle='Not inferred: record separately if performed'} | ConvertTo-Json | Set-Content "$out/PASS.json"
Write-Output "VALIDATION PASS: $out"
