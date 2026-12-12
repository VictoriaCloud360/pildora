# export-pack.ps1 - empaqueta la configuracion de un proyecto (sin medios) para llevarla a otro equipo.
# Uso:
#   powershell -ExecutionPolicy Bypass -File tools\export-pack.ps1 -Project D:\VIDEOS\ISIV-video-redes
#   ... -Out D:\VIDEOS\_export -IncludeSeleccion
# ASCII puro: PowerShell 5.1 sin BOM rompe con acentos.
param(
  [Parameter(Mandatory = $true)][string]$Project,
  [string]$Out = '',
  [switch]$IncludeSeleccion
)
$ErrorActionPreference = 'Stop'
$env:Path = [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User')

$root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$Project = (Resolve-Path $Project).Path
if (-not $Out) { $Out = Join-Path (Split-Path -Parent $Project) '_export' }
New-Item -ItemType Directory -Force -Path $Out | Out-Null

$stamp = Get-Date -Format 'yyyyMMdd-HHmm'
$stage = Join-Path $Out ("stage-$stamp")
$zip   = Join-Path $Out ("pildora-produccion-$stamp.zip")
if (Test-Path $stage) { Remove-Item $stage -Recurse -Force }
New-Item -ItemType Directory -Force -Path $stage | Out-Null

function Copy-Tree($from, $to, $patterns) {
  if (-not (Test-Path $from)) { Write-Host "  (no existe) $from"; return }
  New-Item -ItemType Directory -Force -Path $to | Out-Null
  $n = 0
  Get-ChildItem $from -File -ErrorAction SilentlyContinue | ForEach-Object {
    foreach ($p in $patterns) {
      if ($_.Name -like $p) { Copy-Item $_.FullName -Destination $to -Force; $n++; break }
    }
  }
  Write-Host ("  {0,3} archivos <- {1}" -f $n, $from)
}

# configuracion del proyecto
Copy-Tree (Join-Path $Project 'pildoras') (Join-Path $stage 'pildoras') @('*.json')
Copy-Tree (Join-Path $Project 'brand')    (Join-Path $stage 'brand')    @('*.json')
Copy-Tree (Join-Path $Project 'brand\fonts') (Join-Path $stage 'brand\fonts') @('*.ttf', '*.otf')
Copy-Tree (Join-Path $Project 'scripts')  (Join-Path $stage 'scripts')  @('*.py', '*.ps1')
if (Test-Path (Join-Path $Project 'README.md')) { Copy-Item (Join-Path $Project 'README.md') $stage -Force }
if ($IncludeSeleccion) { Copy-Tree (Join-Path $Project '02_seleccion') (Join-Path $stage '02_seleccion') @('*.md') }

# manifiesto de versiones
$lines = @()
$lines += "pildora export pack"
$lines += "fecha: $(Get-Date -Format 'yyyy-MM-dd HH:mm')"
$lines += "proyecto: $Project"
$lines += ""
foreach ($cmd in @('ffmpeg','ffprobe','python','uv','git')) {
  $c = Get-Command $cmd -ErrorAction SilentlyContinue
  if ($c) { $lines += "$cmd : $($c.Source)" } else { $lines += "$cmd : (no encontrado)" }
}
try { $lines += "ffmpeg version : " + ((ffmpeg -version | Select-Object -First 1) -replace ' Copyright.*','') } catch {}
try { $lines += "python         : " + (& python --version) } catch {}
try { $lines += "uv             : " + (& uv --version) } catch {}
$asrPy = Join-Path $Project 'tools\asr\Scripts\python.exe'
if (Test-Path $asrPy) {
  $lines += "asr venv       : $asrPy"
  try { $lines += (& uv pip list --python $asrPy 2>$null | Select-String -Pattern 'faster-whisper|ctranslate2|^av |tokenizers|huggingface|numpy' | ForEach-Object { "  " + $_.Line.Trim() }) } catch {}
} else { $lines += "asr venv       : (no incluido en el pack; reinstalar)" }
$lines += ""
$lines += "Copiar este pack al equipo destino y seguir docs/LLEVAR-A-OTRO-EQUIPO.md del repo pildora."
$lines | Set-Content (Join-Path $stage 'VERSIONES.txt') -Encoding UTF8

Compress-Archive -Path (Join-Path $stage '*') -DestinationPath $zip -Force
Remove-Item $stage -Recurse -Force
Write-Host "pack: $zip"
Write-Host ("tamano: {0:N1} MB" -f ((Get-Item $zip).Length / 1MB))
