Write-Output "===START SDK UNINSTALL SCRIPT==="
$paths = 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall','HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall'
$list = @()
foreach ($p in $paths) {
  $children = Get-ChildItem $p -ErrorAction SilentlyContinue
  foreach ($c in $children) {
    $prop = Get-ItemProperty $c.PSPath -ErrorAction SilentlyContinue
    if ($prop) { $list += $prop }
  }
}
$items = $list | Where-Object { $_.DisplayName -and ($_.DisplayName -like '*Windows Software Development Kit*' -or ($_.DisplayName -match '19041.685')) }
if (-not $items) { Write-Output 'NOT_FOUND'; exit 0 }
foreach ($u in $items) {
  Write-Output "FOUND: $($u.DisplayName)   Version: $($u.DisplayVersion)"
  $cmd = $u.UninstallString
  Write-Output "UninstallString: $cmd"
  if ($cmd) {
    if ($cmd -match 'msiexec\.exe' -or $cmd -match 'MsiExec') {
      $args = $cmd -replace '.*MsiExec\.exe\s*','' -replace '/I','/X'
      Write-Output "Running: msiexec.exe $args"
      Start-Process -FilePath 'msiexec.exe' -ArgumentList $args -Verb RunAs -Wait
    } else {
      Write-Output "Running cmd /c $cmd"
      Start-Process -FilePath 'cmd.exe' -ArgumentList '/c', $cmd -Verb RunAs -Wait
    }
  } else {
    Write-Output "No UninstallString for $($u.DisplayName); attempting MSI uninstall by GUID if available..."
    if ($u.PSPath -match '\\{([0-9A-Fa-f-]+)\}$') {
      $guid = $Matches[1]
      Write-Output "Using GUID: $guid"
      Start-Process -FilePath 'msiexec.exe' -ArgumentList '/x', "$guid" , '/qn' -Verb RunAs -Wait
    }
  }
}
Write-Output 'UNINSTALLS_DONE'
$installer = Join-Path $env:USERPROFILE 'Downloads\winsdksetup (1).exe'
Write-Output "Installer path: $installer"
if (Test-Path $installer) {
  Write-Output 'Found installer, launching...'
  Start-Process -FilePath $installer -Verb RunAs -Wait
  Write-Output 'INSTALLER_RUN'
} else {
  Write-Output 'INSTALLER_NOT_FOUND'
}
Write-Output '===END SDK UNINSTALL SCRIPT==='