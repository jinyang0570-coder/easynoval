$out = "$env:USERPROFILE\Downloads\jdk-17.msi"
Remove-Item $out -ErrorAction SilentlyContinue

Write-Host "=== Download JDK 17 ==="

# Try 1: Tsinghua mirror
Write-Host "1/3 Tsinghua mirror..."
$env:HTTP_PROXY=""; $env:HTTPS_PROXY=""
curl.exe -L --connect-timeout 30 -o $out "https://mirrors.tuna.tsinghua.edu.cn/Adoptium/17/jdk/x64/windows/OpenJDK17U-jdk_x64_windows_hotspot_17.0.9_9.msi"
$size = (Get-Item $out -ErrorAction SilentlyContinue).Length
if ($size -gt 1MB) { Write-Host "OK: $([math]::Round($size/1MB,1)) MB"; exit 0 }

# Try 2: Huawei Cloud
Write-Host "2/3 Huawei Cloud..."
Remove-Item $out -ErrorAction SilentlyContinue
curl.exe -L --connect-timeout 30 -o $out "https://repo.huaweicloud.com/java/jdk/17.0.9+9/jdk-17.0.9_windows-x64_bin.msi"
$size = (Get-Item $out -ErrorAction SilentlyContinue).Length
if ($size -gt 1MB) { Write-Host "OK: $([math]::Round($size/1MB,1)) MB"; exit 0 }

# Try 3: GitHub via proxy
Write-Host "3/3 GitHub via proxy..."
Remove-Item $out -ErrorAction SilentlyContinue
$env:HTTP_PROXY="http://127.0.0.1:7897"; $env:HTTPS_PROXY="http://127.0.0.1:7897"
curl.exe -L --connect-timeout 30 -o $out "https://github.com/adoptium/temurin17-binaries/releases/download/jdk-17.0.9+9/OpenJDK17U-jdk_x64_windows_hotspot_17.0.9_9.msi"
$size = (Get-Item $out -ErrorAction SilentlyContinue).Length
if ($size -gt 1MB) { Write-Host "OK: $([math]::Round($size/1MB,1)) MB"; exit 0 }

Write-Host "FAIL: all sources failed"
exit 1
