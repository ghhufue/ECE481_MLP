param([switch]$Resume)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
if ($Resume) {python "$root/scripts/build_formal.py" --resume} else {python "$root/scripts/build_formal.py"}
if ($LASTEXITCODE) {throw 'Formal build failed; inspect results/formal'}
python "$root/scripts/analyze_formal.py"
python "$root/scripts/finalize_formal.py"
