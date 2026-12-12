# setup.ps1 - prepara el entorno en Windows.
# Uso:
#   powershell -ExecutionPolicy Bypass -File .\setup.ps1
#   powershell -ExecutionPolicy Bypass -File .\setup.ps1 -Asr     (agrega transcripcion local)
# ASCII puro a proposito: PowerShell 5.1 sin BOM interpreta mal los acentos.
param([switch]$Asr)

$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

function Ok($m) { Write-Host "  OK  $m" -ForegroundColor Green }
function Warn($m) { Write-Host "  !!  $m" -ForegroundColor Yellow }

Write-Host "== 0. Python"
$py = Get-Command python -ErrorAction SilentlyContinue
if ($py) { Ok (& python --version) } else { Warn "falta python 3.10+ en el PATH" }

Write-Host "== 1. FFmpeg"
$ff = Get-Command ffmpeg -ErrorAction SilentlyContinue
if ($ff) { Ok "ffmpeg $($ff.Source)" }
else { Warn "no hay ffmpeg en el PATH. Instalalo con: winget install --id Gyan.FFmpeg -e" }

Write-Host "== 2. Dependencias de Python"
& python -m pip install --user --upgrade pillow yt-dlp 2>&1 | Select-Object -Last 2

Write-Host "== 3. Motor ffmpeg-skill"
$vendor = Join-Path $root 'vendor\ffmpeg-skill'
if (Test-Path (Join-Path $vendor 'scripts\probe.py')) { Ok "ya esta en vendor/" }
else {
  New-Item -ItemType Directory -Force -Path (Join-Path $root 'vendor') | Out-Null
  & git clone --depth 1 https://github.com/kajisho5/ffmpeg-skill.git $vendor
  if (Test-Path (Join-Path $vendor 'scripts\probe.py')) { Ok "clonado" } else { Warn "no se pudo clonar" }
}

Write-Host "== 4. Tipografias"
$fonts = Join-Path $root 'brand\fonts'
New-Item -ItemType Directory -Force -Path $fonts | Out-Null
$base = 'https://github.com/JulietaUla/Montserrat/raw/master/fonts/ttf'
foreach ($f in 'Montserrat-ExtraBold.ttf', 'Montserrat-SemiBold.ttf') {
  $dest = Join-Path $fonts $f
  if (Test-Path $dest) { Ok $f; continue }
  try {
    Invoke-WebRequest -Uri "$base/$f" -OutFile $dest -UseBasicParsing -TimeoutSec 40
    Ok $f
  } catch { Warn "no se pudo bajar $f (ponelo a mano en brand/fonts)" }
}

if ($Asr) {
  Write-Host "== 5. Transcripcion local (faster-whisper)"
  $uv = Get-Command uv -ErrorAction SilentlyContinue
  if (-not $uv) {
    Warn "falta uv. Instalalo con: winget install --id astral-sh.uv -e  (o pip install uv)"
  } else {
    $asr = Join-Path $root 'tools\asr'
    $asrPy = Join-Path $asr 'Scripts\python.exe'
    if (-not (Test-Path $asrPy)) { & uv venv $asr --python 3.12 2>&1 | Select-Object -Last 1 }
    & uv pip install --python $asrPy -r (Join-Path $root 'requirements-asr.txt') 2>&1 | Select-Object -Last 2
    if (Test-Path $asrPy) { Ok "entorno ASR en tools\asr" } else { Warn "no se pudo crear el entorno ASR" }
  }
}

Write-Host "== 6. Doctor"
& python -m pildora doctor
Write-Host "`nListo. Proba: python -m pildora pick `"https://www.youtube.com/watch?v=...`""
