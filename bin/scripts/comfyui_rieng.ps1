# Mở ComfyUI riêng của anh (D:\ComfyUI-Rieng, cổng 8189, model chung D:\AI-Models).
# Đóng cửa sổ này = tắt ComfyUI riêng. Trong lúc nó bật, hàng đợi GPU của Akunarch tự giữ job lại.
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$Host.UI.RawUI.WindowTitle = 'ComfyUI riêng (8189) - đóng cửa sổ này để tắt'

$Dir = 'D:\ComfyUI-Rieng'
$Url = 'http://127.0.0.1:8189'
$LocalAppData = if ($env:LOCALAPPDATA) { $env:LOCALAPPDATA } else { 'C:\Users\Admin\AppData\Local' }
$AkunarchDir = Join-Path $LocalAppData 'Akunarch'
$AkunarchDb = Join-Path $AkunarchDir 'akunarch.db'
$LockFile = Join-Path $AkunarchDir 'personal_comfyui_8189.lock'
$NodeCmd = Get-Command node.exe -ErrorAction SilentlyContinue
$NodeExe = if ($NodeCmd) { $NodeCmd.Source } else { $null }
if (-not $NodeExe -and (Test-Path -LiteralPath 'C:\Program Files\nodejs\node.exe')) {
    $NodeExe = 'C:\Program Files\nodejs\node.exe'
}

function Test-Port([int]$Port) {
    try {
        Invoke-WebRequest "http://127.0.0.1:$Port/system_stats" -UseBasicParsing -TimeoutSec 2 | Out-Null
        return $true
    } catch { return $false }
}

if (Test-Port 8189) {
    Write-Host 'ComfyUI riêng đang bật sẵn, mở trình duyệt.'
    Start-Process $Url
    exit
}

# Akunarch hoặc FilmForge đang dùng card? Kiểm đủ cổng 8187 (Akunarch), 8188 (FilmForge), Blender, worker Python CUDA (Hunyuan3D / Splat / TTS / Comfy) và bảng gpu_jobs chỉ-đọc
function Get-AkunarchBusy {
    $why = @()
    if (Test-Port 8187) { $why += 'ComfyUI của Akunarch (cổng 8187)' }
    if (Test-Port 8188) { $why += 'ComfyUI của FilmForge (cổng 8188)' }
    if (Get-Process blender -ErrorAction SilentlyContinue) { $why += 'Blender' }
    try {
        $pyGpu = Get-CimInstance Win32_Process -Filter "Name = 'python.exe'" -ErrorAction SilentlyContinue |
            Where-Object {
                ($_.CommandLine -match 'sculpt_concept|sculpt_hero_parts|convert_image_to_splat_ply|synthesize_local_tts|comfy_run_workflow|Hunyuan3D|VieNeu-TTS|OmniVoice') -and ($_.CommandLine -notmatch '--target\s+remote')
            }
        if ($pyGpu) { $why += 'Worker Python CUDA (Hunyuan3D / Splat / TTS)' }
    } catch {}
    if ($NodeExe -and (Test-Path -LiteralPath $AkunarchDb)) {
        try {
            $js = 'const { DatabaseSync } = require("node:sqlite"); const db = new DatabaseSync(process.argv[1], { readOnly: true, timeout: 1500 }); try { db.exec("PRAGMA query_only = ON"); const r = db.prepare("SELECT COUNT(*) AS n FROM gpu_jobs WHERE status = ''running'' AND NOT (worker_kind = ''comfyui'' AND COALESCE(json_extract(payload_json, ''$.mode''), '''') = ''comfy_workflow'' AND LOWER(COALESCE(json_extract(payload_json, ''$.target''), '''')) = ''remote'')").get(); process.stdout.write(String((r && r.n) || 0)); } finally { db.close(); }'
            $runningCnt = & $NodeExe -e $js $AkunarchDb 2>$null
            $nJobs = 0
            if ($runningCnt -and [int]::TryParse([string]$runningCnt, [ref]$nJobs) -and $nJobs -gt 0) {
                $why += "Hàng đợi GPU Akunarch đang chạy $nJobs job"
            }
        } catch {}
    }
    return $why
}
$busy = Get-AkunarchBusy
if ($busy) {
    Write-Host ("Card đồ hoạ đang bận: " + ($busy -join ', ') + '.') -ForegroundColor Yellow
    Write-Host 'Mở chồng lên có thể tràn VRAM (16 GB). Em sẽ đợi việc đó xong rồi tự mở.'
    Write-Host 'Muốn mở luôn thì bấm phím M.'
    while ($busy) {
        Start-Sleep -Seconds 5
        if ([Console]::KeyAvailable -and [Console]::ReadKey($true).Key -eq 'M') { break }
        $busy = Get-AkunarchBusy
    }
}

Write-Host 'Đang bật ComfyUI riêng... (lần đầu mất khoảng 30 giây, trình duyệt tự mở)'
[System.IO.Directory]::CreateDirectory($AkunarchDir) | Out-Null
$selfProc = Get-Process -Id $PID -ErrorAction SilentlyContinue
$selfExe = if ($selfProc -and $selfProc.Path) { $selfProc.Path } else { '' }
$lockJson = [pscustomobject]@{
    pid        = $PID
    exe        = $selfExe
    port       = 8189
    started_at = (Get-Date).ToString('o')
} | ConvertTo-Json -Compress
[System.IO.File]::WriteAllText($LockFile, $lockJson, [System.Text.Encoding]::UTF8)

try {
    Set-Location -LiteralPath $Dir
    & "$Dir\.venv\Scripts\python.exe" main.py --port 8189 --enable-manager --auto-launch
} finally {
    Remove-Item -LiteralPath $LockFile -Force -ErrorAction SilentlyContinue
}
