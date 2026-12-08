param([Parameter(Mandatory=$true)][string]$Port,[ValidateSet('B0','B1')][string]$Variant='B0')
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$bundle="$root/release/formal/$Variant"
python "$root/scripts/verify_bundle.py" $bundle
if ($LASTEXITCODE) {throw 'Bundle hash check failed'}
$tcp=New-Object Net.Sockets.TcpClient
try {$tcp.Connect('127.0.0.1',3121)} catch {Start-Process 'D:/Xilinx/Vitis/2022.1/bin/hw_server.bat' -WindowStyle Hidden; Start-Sleep -Seconds 3} finally {$tcp.Dispose()}
& 'D:/Xilinx/Vitis/2022.1/bin/xsct.bat' "$root/demo/run_jtag.tcl" $bundle
if ($LASTEXITCODE) {throw 'JTAG download failed'}
$stamp=Get-Date -Format 'yyyyMMdd_HHmmss'
$out="$root/results/board/$Variant`_$stamp"
New-Item -ItemType Directory -Force $out | Out-Null
foreach ($n in @(1,7,64)) {
 python "$bundle/host/serial_client.py" --port $Port --batch-size $n --repeat 10 --out "$out/batch$n.csv"
 if ($LASTEXITCODE) {throw 'UART result validation failed'}
 python "$root/host/summarize_board.py" "$out/batch$n.csv"
}
Copy-Item "$bundle/manifest.json" "$out/release_manifest.json"
