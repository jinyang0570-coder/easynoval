$kits='C:\Program Files (x86)\Windows Kits\10\Lib'
Write-Output '=== Windows Kits Lib Path Check ==='
if (Test-Path $kits) {
  Write-Output "PathExists: $kits"
  $f = Get-ChildItem -Path $kits -Recurse -Filter kernel32.lib -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($f -ne $null) { Write-Output "Found kernel32.lib: $($f.FullName)" } else { Write-Output 'kernel32.lib NOT found under Windows Kits' }
} else { Write-Output "Windows Kits path NOT present: $kits" }

Write-Output '=== MSVC Tools Check (cl.exe/link.exe) ==='
$cl = Get-Command cl.exe -ErrorAction SilentlyContinue
if ($cl -ne $null) { Write-Output "cl.exe: $($cl.Path)" } else { Write-Output 'cl.exe not found in PATH' }
$link = Get-Command link.exe -ErrorAction SilentlyContinue
if ($link -ne $null) { Write-Output "link.exe: $($link.Path)" } else { Write-Output 'link.exe not found in PATH' }

Write-Output '=== VisualStudio Packages Cache Size ==='
$s = (Get-ChildItem 'C:\ProgramData\Microsoft\VisualStudio\Packages' -Recurse -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum
if ($s) { Write-Output ("PackagesMB: " + [Math]::Round($s/1MB,2)) } else { Write-Output 'PackagesMB: 0' }
