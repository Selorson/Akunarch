@echo off
set "WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS=--remote-debugging-port=9241 --ignore-gpu-blocklist --enable-webgl --enable-gpu-rasterization"
start "" "%LOCALAPPDATA%\Akunarch\akunarch.exe"
