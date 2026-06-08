Write-Output "Waiting for uninstall processes to complete..."
do {
  $procs = Get-Process winsdksetup,msiexec -ErrorAction SilentlyContinue
  if ($procs) {
    $names = ($procs | Select-Object -ExpandProperty ProcessName -Unique) -join ', '
    Write-Output "Still running: $names (checking every 5s)..."
    Start-Sleep -Seconds 5
  }
} while ($procs)
Write-Output "ALL_UNINSTALL_DONE"

# Verify old SDK is gone
$paths = 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall','HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall'
$list = @()
foreach ($p in $paths) {
  $children = Get-ChildItem $p -ErrorAction SilentlyContinue
  foreach ($c in $children) {
    $prop = Get-ItemProperty $c.PSPath -ErrorAction SilentlyContinue
    if ($prop) { $list += $prop }
  }
}
$remaining = $list | Where-Object { $_.DisplayName -and ($_.DisplayName -like '*Windows Software Development Kit*') }
if ($remaining) {
  Write-Output "Remaining SDKs:"
  foreach ($r in $remaining) {
    Write-Output "  $($r.DisplayName) $($r.DisplayVersion)"
  }
} else {
  Write-Output "All SDKs uninstalled. Ready to install."
}

Write-Output "=== Launching new installer ==="
$installer = Join-Path $env:USERPROFILE 'Downloads\winsdksetup (1).exe'
if (Test-Path $installer) {
  & $installer
  Write-Output "INSTALLER_LAUNCHED"
} else {
  Write-Output "INSTALLER_NOT_FOUND"
}