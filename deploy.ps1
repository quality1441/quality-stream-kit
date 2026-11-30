# Copy this bundle to the folder in deploy.local.json.
# An existing config.json at the destination is left in place.
# Stream-day files in chat\stats are not copied and are not deleted.

$ErrorActionPreference = 'Stop'
$Root = $PSScriptRoot
$localPath = Join-Path $Root 'deploy.local.json'
if (-not (Test-Path -LiteralPath $localPath)) {
  throw "Missing deploy.local.json. Copy deploy.local.example.json and set destination."
}
$local = Get-Content -LiteralPath $localPath -Raw | ConvertFrom-Json
$Destination = [string]$local.destination
if (-not $Destination) {
  throw "deploy.local.json needs a destination folder."
}

New-Item -ItemType Directory -Force -Path $Destination | Out-Null
Write-Host "Copying to $Destination"

$excludeDirs = @('chat\stats', '__pycache__', '.git', 'exports')
$files = Get-ChildItem -LiteralPath $Root -Recurse -File | Where-Object {
  $relative = $_.FullName.Substring($Root.Length).TrimStart('\')
  if ($relative -eq 'config.json' -or $relative -eq 'deploy.local.json') { return $false }
  foreach ($dir in $excludeDirs) {
    if ($relative -eq $dir -or $relative.StartsWith($dir + '\')) { return $false }
  }
  if ($_.Extension -eq '.pyc') { return $false }
  return $true
}

foreach ($file in $files) {
  $relative = $file.FullName.Substring($Root.Length).TrimStart('\')
  $target = Join-Path $Destination $relative
  $parent = Split-Path -Parent $target
  if (-not (Test-Path -LiteralPath $parent)) {
    New-Item -ItemType Directory -Force -Path $parent | Out-Null
  }
  Copy-Item -LiteralPath $file.FullName -Destination $target -Force
}

$destConfig = Join-Path $Destination 'config.json'
if (Test-Path -LiteralPath $destConfig) {
  Write-Host "config.json already there, left it"
} else {
  Copy-Item -LiteralPath (Join-Path $Root 'config.example.json') -Destination $destConfig
  Write-Host "config.json created from the example. Fill it in there."
}

$python = Get-Command py -ErrorAction SilentlyContinue
if (-not $python) { $python = Get-Command python -ErrorAction SilentlyContinue }
if ($python) {
  Push-Location $Destination
  try {
    & $python.Source -c "import bundle_config; bundle_config.write_brand_js()"
    Write-Host "config.js refreshed from config.json"
  } finally {
    Pop-Location
  }
} else {
  Write-Host "Python was not on PATH, so config.js was copied as-is."
}

Write-Host "Next: config GUI OBS section, or Tools, Scripts, add $Destination\qaulity_obs.py"
