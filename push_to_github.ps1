# easynoval — Push to GitHub script
# Run this script after installing git

$repoUrl = "https://github.com/jinyang0570-coder/easynoval.git"

# Check if git is available
$gitPath = Get-Command git.exe -ErrorAction SilentlyContinue
if (-not $gitPath) {
    $gitPath = "C:\Program Files\Git\bin\git.exe"
    $env:Path = "C:\Program Files\Git\bin;C:\Program Files\Git\cmd;$env:Path"
}

Write-Host "Using git: $((Get-Command git.exe -ErrorAction SilentlyContinue).Source)"

# Navigate to project directory
Set-Location "E:\study\easynoval"

# Initialize git repo
Write-Host "=== Initializing git repository ==="
git init
git add -A
git commit -m "Initial commit: easynoval novel writing pipeline"
git branch -M main

# Add remote
Write-Host "=== Adding remote: $repoUrl ==="
git remote add origin $repoUrl

# Push to GitHub
Write-Host "=== Pushing to GitHub ==="
git push -u origin main

Write-Host ""
Write-Host "=== Done! ==="
Write-Host "Visit: https://github.com/jinyang0570-coder/easynoval"
