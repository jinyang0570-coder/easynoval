Write-Output "=== CHECKING INSTALLATION STATUS ==="

# Check for running setup processes
Write-Output "--- Running setup processes ---"
Get-CimInstance -ClassName Win32_Process | Where-Object { $_.Name -ieq 'msiexec.exe' -or $_.Name -ieq 'winsdksetup.exe' } | ForEach-Object {
  Write-Output "PID: $($_.ProcessId)  Name: $($_.Name)  Created: $($_.CreationDate)"
  $cmd = $_.CommandLine
  if ($cmd -and $cmd.Length -gt 0) {
    Write-Output "  CommandLine: $cmd"
  }
  Write-Output ""
}

# Check registry for all SDK entries
Write-Output "--- Installed Windows SDK entries ---"
$paths = 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall','HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall'
$list = @()
foreach ($p in $paths) {
  $children = Get-ChildItem $p -ErrorAction SilentlyContinue
  foreach ($c in $children) {
    $prop = Get-ItemProperty $c.PSPath -ErrorAction SilentlyContinue
    if ($prop) { $list += $prop }
  }
}
$sdks = $list | Where-Object { $_.DisplayName -and ($_.DisplayName -like '*Windows Software Development Kit*') }
if ($sdks) {
  foreach ($s in $sdks) {
    Write-Output "  $($s.DisplayName)  Version: $($s.DisplayVersion)"
  }
} else {
  Write-Output "  (none found)"
}

# Check if the installer file still exists
$installer = Join-Path $env:USERPROFILE 'Downloads\winsdksetup (1).exe'
if (Test-Path $installer) {
  Write-Output "--- Installer file: EXISTS at $installer ---"
} else {
  Write-Output "--- Installer file: NOT FOUND at $installer ---"
}

# Check if winsdksetup already ran from the uninstall script (check package cache for new entries)
Write-Output "--- Checking Package Cache ---"
$cacheDirs = Get-ChildItem 'C:\ProgramData\Package Cache\' -ErrorAction SilentlyContinue | Where-Object { $_.Name -like '*winsdk*' -or $_.Name -like '*Windows SDK*' -or $_.Name -like '*Windows Kits*' }
if ($cacheDirs) {
  foreach ($d in $cacheDirs) {
    Write-Output "  $($d.FullName)  Modified: $($d.LastWriteTime)"
  }
} else {
  Write-Output "  (no winsdk-related entries found)"
}

# Check Windows Kits folder
Write-Output "--- Windows Kits 10 folder ---"
$kitsDir = 'C:\Program Files (x86)\Windows Kits\10'
if (Test-Path $kitsDir) {
  Write-Output "  $kitsDir EXISTS"
  $subdirs = Get-ChildItem "$kitsDir\*" -Directory -ErrorAction SilentlyContinue | Select-Object Name, LastWriteTime
  foreach ($d in $subdirs) {
    Write-Output "    $($d.Name)  Updated: $($d.LastWriteTime)"
  }
} else {
  Write-Output "  $kitsDir NOT FOUND"
}

Write-Output "=== DONE ==="