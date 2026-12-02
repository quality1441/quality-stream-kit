# Copy the OBS runtime slice to the folder in deploy.local.json.
# An existing config.json at the destination is left in place.
# Stream-day files in chat\stats and chat-config.json are not copied.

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

$rootFiles = @('qaulity_obs.py', 'bundle_config.py', 'scenes.py')
$dirs = @('layouts', 'chat', 'music', 'alerts', 'fonts')
$skipNames = @('__pycache__', '.git', 'stats')

function Should-Copy([string]$relative) {
  $rel = $relative.Replace('/', '\')
  $base = Split-Path -Leaf $rel
  if ($base -eq 'config.json' -or $base -eq 'deploy.local.json' -or $base -eq 'chat-config.json') {
    return $false
  }
  if ($base.EndsWith('.pyc')) { return $false }
  if ($base.StartsWith('test_') -and $base.EndsWith('.py')) { return $false }
  if ($base -ieq 'README.md') { return $false }
  $parts = $rel.Split('\')
  foreach ($part in $parts) {
    if ($skipNames -contains $part) { return $false }
  }
  if ($parts.Length -eq 1) {
    return $rootFiles -contains $rel
  }
  return $dirs -contains $parts[0]
}

New-Item -ItemType Directory -Force -Path $Destination | Out-Null
Write-Host "Copying OBS runtime to $Destination"

$files = Get-ChildItem -LiteralPath $Root -Recurse -File | Where-Object {
  $relative = $_.FullName.Substring($Root.Length).TrimStart('\')
  return Should-Copy $relative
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
  Write-Host "Python was not on PATH, so config.js was not regenerated."
}

Write-Host "Next: config GUI OBS section, or Tools, Scripts, add $Destination\qaulity_obs.py"
