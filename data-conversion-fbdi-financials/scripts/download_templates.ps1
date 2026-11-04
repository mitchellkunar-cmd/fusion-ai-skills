# Download Oracle FBDI XLSM templates from the public webfolder.
# Oracle returns 403 without a browser User-Agent, so one is set below.
# The XLSM filenames match the "XLSM:" names in references/object-catalog.md.
# Usage:
#   ./download_templates.ps1 -Release fbdi-26b -OutDir .\templates -Files JournalImportTemplate.xlsm,DailyRatesImportTemplate.xlsm
param(
  [string]$Release = "fbdi-26b",
  [string]$OutDir  = ".",
  [Parameter(Mandatory=$true)][string[]]$Files
)
$base = "https://www.oracle.com/webfolder/technetwork/docs/$Release/fbdi/xlsm/"
$ua   = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"
New-Item -ItemType Directory -Force $OutDir | Out-Null
foreach ($f in $Files) {
  $out = Join-Path $OutDir $f
  try {
    Invoke-WebRequest -Uri ($base + $f) -OutFile $out -UserAgent $ua -TimeoutSec 60 -ErrorAction Stop
    Write-Output "OK   $f  ($((Get-Item $out).Length) bytes)"
  } catch {
    Write-Output "FAIL $f  $($_.Exception.Message)"
  }
}
