# Skrip Reset Bersih Seluruh Data Lokal Virtual RFID Sawit
# Jalankan dari folder utama proyek: .\reset_data.ps1

Write-Host "Membersihkan cache JSON, riwayat scan, dan foto uploads..." -ForegroundColor Yellow

"[]" | Set-Content -Path "$PSScriptRoot\backend\tbs_cache.json" -Encoding UTF8
"[]" | Set-Content -Path "$PSScriptRoot\backend\tbs_log_cache.json" -Encoding UTF8
"[]" | Set-Content -Path "$PSScriptRoot\backend\mill_scans_history.json" -Encoding UTF8
"{}" | Set-Content -Path "$PSScriptRoot\backend\sift_features_cache.json" -Encoding UTF8

Get-ChildItem -Path "$PSScriptRoot\backend\uploads" -File -Recurse -ErrorAction SilentlyContinue | Remove-Item -Force

$pythonExe = "C:\Users\araakie\miniconda3\python.exe"
if (-not (Test-Path $pythonExe)) { $pythonExe = "python" }

& $pythonExe -c "import sqlite3; conn=sqlite3.connect(r'$PSScriptRoot\backend\haqi_dashboard.db'); conn.execute('DELETE FROM tbs_ingested'); conn.execute('DELETE FROM tbs_stream_log'); conn.commit(); conn.close()"

$conn = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue
if ($conn) {
    Stop-Process -Id $conn.OwningProcess -Force -ErrorAction SilentlyContinue
    Write-Host "Server lama di port 8000 dihentikan (PID: $($conn.OwningProcess))." -ForegroundColor Cyan
}

Write-Host "Selesai! Semua data lokal sudah bersih. Jalankan 'node server.js' untuk memulai ulang." -ForegroundColor Green
