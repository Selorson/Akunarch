# Bản debug cách ly Akunarch cho GĐ5 Flycam (dựng lại theo ledger F29).
# - AKUNARCH_DATA_DIR = bản chép akunarch.db (DB sống không bị đụng)
# - WEBVIEW2_USER_DATA_FOLDER riêng, CDP 127.0.0.1:9241
# - Kho dự án giữ E:\Akunarch\projects (đường bay thử tên gd5-*), không đặt AKUNARCH_PROJECTS_DIR
param([switch]$FreshDb)
$ErrorActionPreference = 'Stop'
$root = Join-Path $env:TEMP 'akunarch-flycam-debug'  # ngoài repo: bản chép DB + hồ sơ WebView2
$data = Join-Path $root 'akdata'
$wv = Join-Path $root 'akwebview'
$exe = 'E:\Akunarch\app\src-tauri\target\debug\akunarch.exe'
$live = Join-Path $env:LOCALAPPDATA 'Akunarch\akunarch.db'

if (Get-Process akunarch -ErrorAction SilentlyContinue) { throw 'Đang có akunarch.exe chạy — tắt trước để khỏi giành cổng 9241.' }
New-Item -ItemType Directory -Force $data, $wv | Out-Null
$dbCopy = Join-Path $data 'akunarch.db'
if ($FreshDb -or -not (Test-Path $dbCopy)) {
    Copy-Item $live $dbCopy -Force
    Write-Output "chép DB: $live -> $dbCopy"
}
$env:AKUNARCH_DATA_DIR = $data
$env:WEBVIEW2_USER_DATA_FOLDER = $wv
$env:WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS = '--remote-debugging-port=9241 --ignore-gpu-blocklist --enable-webgl --use-angle=d3d11'
$p = Start-Process -FilePath $exe -PassThru
Write-Output "akunarch debug pid=$($p.Id) data=$data"
for ($i = 0; $i -lt 60; $i++) {
    try { $j = Invoke-RestMethod 'http://127.0.0.1:9241/json/list' -TimeoutSec 1; if ($j | Where-Object type -eq 'page') { Write-Output 'CDP 9241 sẵn sàng'; exit 0 } } catch {}
    Start-Sleep -Milliseconds 500
}
throw 'CDP 9241 không lên trong 30 s'
