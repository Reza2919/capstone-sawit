param(
    [string]$Photos,
    [string]$Video,
    [string]$Reference,
    [string]$Identities,
    [ValidateSet('cpu','cuda')][string]$Device='cpu',
    [ValidateRange(0,128)][int]$CpuThreads=0
)
$ErrorActionPreference='Stop'
$projectRoot=Split-Path -Parent $PSScriptRoot
$moduleRoot=Join-Path $projectRoot 'sawit_biometrik'
$environmentName=if ($Device -eq 'cuda') { '.venv-gpu' } else { '.venv' }
$pythonPath=Join-Path $projectRoot ($environmentName+'\Scripts\python.exe')
if (-not (Test-Path -LiteralPath $pythonPath)) { throw "Environment belum tersedia: $pythonPath" }
if (-not $Photos) { $Photos=Join-Path $moduleRoot 'foto_pendaftaran' }
if (-not $Video) { $Video=Join-Path $moduleRoot 'tbsnew.mp4' }
$outputPath=Join-Path $moduleRoot ('output_capstone_'+(Get-Date -Format 'yyyyMMdd_HHmmss_fff'))
$commandArgs=@((Join-Path $moduleRoot 'capstone_local.py'),'--video',$Video,'--weights',(Join-Path $moduleRoot 'best.pt'),'--out',$outputPath,'--device',$Device)
if ($Reference) {
    $commandArgs+=@('--reference',$Reference)
} else {
    $commandArgs+=@('--photos',$Photos)
    if (-not $Identities) {
        $candidate=Join-Path $Photos 'identities.json'
        if (Test-Path -LiteralPath $candidate) { $Identities=$candidate }
    }
    if ($Identities) { $commandArgs+=@('--identities',$Identities) }
}
if ($CpuThreads -gt 0) { $commandArgs+=@('--cpu-threads',[string]$CpuThreads) }
& $pythonPath -u @commandArgs
if ($LASTEXITCODE -ne 0) { throw "Pipeline gagal. Periksa run_status.json di $outputPath" }
Write-Output "Selesai. Laporan: $outputPath\laporan.html"
