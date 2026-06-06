# easynoval — Git and GitHub setup script
# Run this AFTER installing git (https://git-scm.com/downloads/win)

# 1. Initialize git repo
git init
git add -A
git commit -m "Initial commit: easynoval — Easy novel writing pipeline"

# 2. Create GitHub repository (requires gh CLI or manual)
# Option A: Using GitHub CLI (https://cli.github.com/)
# gh repo create easynoval --public --source=. --push

# Option B: Create repo on GitHub.com first, then:
# git remote add origin https://github.com/YOUR_USERNAME/easynoval.git
# git branch -M main
# git push -u origin main

Write-Host "=== easynoval initialized ==="
Write-Host "Next steps:"
Write-Host "1. Install git from https://git-scm.com/downloads/win"
Write-Host "2. Create a repo at https://github.com/new (name: easynoval)"
Write-Host "3. Run: git remote add origin https://github.com/YOUR_USERNAME/easynoval.git"
Write-Host "4. Run: git branch -M main"
Write-Host "5. Run: git push -u origin main"
Write-Host ""
Write-Host "Or install GitHub CLI (https://cli.github.com/) and uncomment line 10 in this script."
