# CoinDozer 本地一键发版：构建 → 打 fpk → 推 tag → 直接上传 GitHub Release 附件
# 不再依赖 GitHub Actions（tag 触发的工作流已删除），失败/成功都在本地一眼可见。
#
#   .\tools\release.ps1                 # 完整发版（版本号取自 CoinDozer-fpk\coindozer\manifest）
#   .\tools\release.ps1 -SkipBuild      # 用现有产物，只补推 git 和 Release 附件
#   .\tools\release.ps1 -SkipGit        # 只重建并刷新 Release 附件（不提交、不推 tag）
#
param(
  [switch]$SkipBuild,
  [switch]$SkipGit
)

$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $repo

$owner = 'liangleionline'
$reponame = 'CoinDozer'

# ---------- 1. 版本号 ----------
$manifestPath = Join-Path $repo 'CoinDozer-fpk\coindozer\manifest'
$ver = ((Select-String -LiteralPath $manifestPath -Pattern '^version' | Select-Object -First 1).Line -split '=')[1].Trim()
$changelog = ((Select-String -LiteralPath $manifestPath -Pattern '^changelog' | Select-Object -First 1).Line -split '=', 2)[1].Trim()
Write-Host "== version $ver" -ForegroundColor Cyan

# ---------- 2. 构建 ----------
if (-not $SkipBuild) {
  Write-Host '== build html'
  Push-Location (Join-Path $repo 'CoinDozer-build')
  node build.mjs
  if ($LASTEXITCODE -ne 0) { Pop-Location; throw 'build.mjs 失败' }
  Pop-Location

  Write-Host '== build fpk'
  Push-Location (Join-Path $repo 'CoinDozer-fpk')
  python .\build_fpk.py
  if ($LASTEXITCODE -ne 0) { Pop-Location; throw 'build_fpk.py 失败' }
  Pop-Location
}

# ---------- 3. 整理附件 ----------
$htmlSrc = Join-Path $repo 'CoinDozer-推币机.html'
$fpkSrc = Join-Path $repo "CoinDozer-fpk\dist\coindozer-$ver.fpk"
if (-not (Test-Path $htmlSrc)) { throw "缺少构建产物：$htmlSrc" }
if (-not (Test-Path $fpkSrc)) { throw "缺少 fpk 产物：$fpkSrc" }

$outDir = Join-Path $repo 'dist-release'
New-Item -ItemType Directory -Force -Path $outDir | Out-Null
$htmlOut = Join-Path $outDir "coindozer-$ver.html"
$fpkOut = Join-Path $outDir "coindozer-$ver.fpk"
Copy-Item $htmlSrc $htmlOut -Force
Copy-Item $fpkSrc $fpkOut -Force
Write-Host ("== assets: {0} ({1:N0} B) / {2} ({3:N0} B)" -f (Split-Path $htmlOut -Leaf), (Get-Item $htmlOut).Length, (Split-Path $fpkOut -Leaf), (Get-Item $fpkOut).Length)

# ---------- 4. git ----------
if (-not $SkipGit) {
  git add -A
  $dirty = git status --porcelain
  if ($dirty) {
    git commit -m "推币机 v$ver"
    if ($LASTEXITCODE -ne 0) { throw 'git commit 失败' }
  } else {
    Write-Host '== 工作区干净，跳过 commit'
  }
  git tag -f "v$ver"
  git push origin main
  if ($LASTEXITCODE -ne 0) { throw 'git push main 失败' }
  git push origin "v$ver" --force
  if ($LASTEXITCODE -ne 0) { throw "git push tag v$ver 失败" }
  Write-Host "== git 已推送 main + tag v$ver"
}

# ---------- 5. token ----------
$env:GIT_TERMINAL_PROMPT = '0'
$credInput = "protocol=https`nhost=github.com`n`n"
$cred = ($credInput | git credential fill) 2>$null
$tok = ($cred -split "`n" | Where-Object { $_ -like 'password=*' } | Select-Object -First 1) -replace 'password=', ''
if (-not $tok) { throw '取不到 GitHub token（凭据管理器里没有 git:https://github.com）' }

$headers = @{
  Authorization = "Bearer $tok"
  Accept        = 'application/vnd.github+json'
  'User-Agent'  = 'coindozer-release'
}
$api = "https://api.github.com/repos/$owner/$reponame"
$upload = "https://uploads.github.com/repos/$owner/$reponame"

$body = @"
$changelog

## 附件

- ``coindozer-$ver.html`` —— 单文件网页版，双击即玩（离线可用）
- ``coindozer-$ver.fpk`` —— 飞牛 fnOS 应用包（未签名，应用中心手动安装）

详见 [README](https://github.com/$owner/$reponame#readme)。
"@

# ---------- 6. Release 存在则更新，不存在则创建 ----------
$rel = $null
try { $rel = Invoke-RestMethod -Uri "$api/releases/tags/v$ver" -Headers $headers } catch { $rel = $null }

$payloadObj = @{
  name       = "推币机 v$ver"
  body       = $body
  draft      = $false
  prerelease = $false
}
if (-not $rel) { $payloadObj['tag_name'] = "v$ver" }
$tmpJson = Join-Path $env:TEMP "coindozer-release-$ver.json"
[IO.File]::WriteAllText($tmpJson, ($payloadObj | ConvertTo-Json -Depth 3), (New-Object System.Text.UTF8Encoding($false)))

if ($rel) {
  $out = & curl.exe -s -X PATCH -H "Authorization: Bearer $tok" -H 'Accept: application/vnd.github+json' -H 'Content-Type: application/json; charset=utf-8' --data-binary "@$tmpJson" "$api/releases/$($rel.id)"
  $rel = $out | ConvertFrom-Json
  Write-Host "== release v$ver 已存在，已更新说明（id=$($rel.id)）"
} else {
  $out = & curl.exe -s -X POST -H "Authorization: Bearer $tok" -H 'Accept: application/vnd.github+json' -H 'Content-Type: application/json; charset=utf-8' --data-binary "@$tmpJson" "$api/releases"
  $rel = $out | ConvertFrom-Json
  if (-not $rel.id) { throw "创建 Release 失败：$out" }
  Write-Host "== release v$ver 已创建（id=$($rel.id)）"
}

# ---------- 7. 删同名旧附件，再上传 ----------
foreach ($asset in @($rel.assets)) {
  & curl.exe -s -X DELETE -H "Authorization: Bearer $tok" -H 'Accept: application/vnd.github+json' "$api/releases/assets/$($asset.id)" | Out-Null
  Write-Host "== 移除旧附件 $($asset.name)"
}

# GitHub 删除附件是异步的，同名再上传会报 already_exists，这里等到同名附件真的消失
if (@($rel.assets).Count -gt 0) {
  for ($i = 0; $i -lt 20; $i++) {
    Start-Sleep -Seconds 1
    $left = Invoke-RestMethod -Uri "$api/releases/$($rel.id)/assets" -Headers $headers
    if (@($left).Count -eq 0) { break }
  }
}

foreach ($file in @($htmlOut, $fpkOut)) {
  $name = Split-Path $file -Leaf
  $ok = $false
  for ($try = 1; $try -le 6; $try++) {
    $out = & curl.exe -s -X POST -H "Authorization: Bearer $tok" -H 'Accept: application/vnd.github+json' -H 'Content-Type: application/octet-stream' --data-binary "@$file" "$upload/releases/$($rel.id)/assets?name=$name"
    $a = $out | ConvertFrom-Json
    if ($a.name) {
      Write-Host ("== 上传 {0}（{1:N0} B）" -f $a.name, $a.size)
      $ok = $true
      break
    }
    Write-Host "== 上传 $name 第 $try 次失败：$($a.message) $($a.errors.code)"
    Start-Sleep -Seconds 2
  }
  if (-not $ok) { throw "上传 $name 失败" }
}

# ---------- 8. 旧版本清理 ----------
# 暂停「只留最新 3 版」：近期按用户要求，Release 一律保留不删。
# 需要恢复时把 $pruneOldReleases 改成 $true。
$pruneOldReleases = $false
$rels = Invoke-RestMethod -Uri "$api/releases?per_page=100" -Headers $headers
$sorted = @($rels | Sort-Object { [datetime]$_.created_at } -Descending)
$drop = @()
if ($pruneOldReleases) { $drop = @($sorted | Select-Object -Skip 3) }
foreach ($old in $drop) {
  & curl.exe -s -X DELETE -H "Authorization: Bearer $tok" -H 'Accept: application/vnd.github+json' "$api/releases/$($old.id)" | Out-Null
  & curl.exe -s -X DELETE -H "Authorization: Bearer $tok" -H 'Accept: application/vnd.github+json' "$api/git/refs/tags/$($old.tag_name)" | Out-Null
  Write-Host "== 删除旧版本 $($old.tag_name)"
}
Write-Host ("== Release 总数：{0}（{1}）" -f $sorted.Count, $(if ($pruneOldReleases) { '保留最新 3 版' } else { '全部保留' }))
Write-Host '== 完成' -ForegroundColor Green
