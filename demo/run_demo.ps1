param([string]$Port='')
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
if (!$Port) {$Port=(python "$root/host/detect_board.py").Trim();if ($LASTEXITCODE) {throw 'UART detection failed'}}
$bundle="$root/release/final/B1"
python "$root/scripts/verify_bundle.py" $bundle
if ($LASTEXITCODE) {throw 'Frozen release hash mismatch'}
$tcp=New-Object Net.Sockets.TcpClient
try {$tcp.Connect('127.0.0.1',3121)} catch {Start-Process 'D:/Xilinx/Vitis/2022.1/bin/hw_server.bat' -WindowStyle Hidden; Start-Sleep -Seconds 3} finally {$tcp.Dispose()}
$out="$root/results/demo/$(Get-Date -Format 'yyyyMMdd_HHmmss')"
New-Item -ItemType Directory -Force $out | Out-Null
& 'D:/Xilinx/Vitis/2022.1/bin/xsct.bat' "$root/demo/run_jtag.tcl" $bundle 2>&1 | Tee-Object "$out/jtag.log"
if ($LASTEXITCODE) {throw 'JTAG reload failed'}
python "$bundle/host/serial_client.py" --port $Port --batch-size 64 --repeat 1 --out "$out/demo.csv" 2>&1 | Tee-Object "$out/console.log"
if ($LASTEXITCODE) {throw 'Demo inference mismatch'}
python "$root/host/show_demo.py" "$out/demo.csv" | Tee-Object -Append "$out/console.log"
Copy-Item "$bundle/manifest.json" "$out/release_manifest.json"
Write-Output "DEMO PASS: $out"
