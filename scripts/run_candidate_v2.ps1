param(
    [string]$Photos,
    [string]$Video,
    [string]$Weights,
    [string]$RipenessWeights,
    [string]$Reference,
    [string]$Identities,
    [ValidateSet('overlay','sidebar')][string]$HudLayout='overlay',
    [ValidateSet('cpu','cuda')][string]$Device='cuda',
    [ValidateRange(1,128)][int]$CpuThreads=4
)
$ErrorActionPreference='Stop'
$projectRoot=Split-Path -Parent $PSScriptRoot
$moduleRoot=Join-Path $projectRoot 'sawit_biometrik'
$environmentName=if ($Device -eq 'cuda') { '.venv-gpu' } else { '.venv' }
$pythonPath=Join-Path $projectRoot ($environmentName+'\Scripts\python.exe')
if (-not $Photos) { $Photos=Join-Path $moduleRoot 'foto_pendaftaran' }
if (-not $Video) { $Video=Join-Path $moduleRoot 'tbsnew.mp4' }
if (-not $Weights) { $Weights=Join-Path $moduleRoot 'output_accumulation_trial_20261204\training\weights\best.pt' }
foreach ($requiredPath in @($pythonPath,$Video,$Weights)) {
    if (-not (Test-Path -LiteralPath $requiredPath -PathType Leaf)) { throw "File belum tersedia: $requiredPath. Bobot/data lokal tidak ikut Git; gunakan parameter path yang sesuai." }
}
$outputPath=Join-Path $moduleRoot ('output_candidate_v2_'+(Get-Date -Format 'yyyyMMdd_HHmmss_fff'))
$commandArgs=@((Join-Path $moduleRoot 'capstone_local.py'),'--video',$Video,'--weights',$Weights,'--out',$outputPath,'--device',$Device,'--cpu-threads',[string]$CpuThreads,'--feature-preprocessing','resnet_default','--feature-roi-source','detector','--tracker',(Join-Path $moduleRoot 'trackers\bytetrack_candidate.yaml'))
$commandArgs+=@('--hud-layout',$HudLayout)
if ($RipenessWeights) {
    if (-not (Test-Path -LiteralPath $RipenessWeights -PathType Leaf)) { throw "Bobot kematangan belum tersedia: $RipenessWeights" }
    $commandArgs+=@('--ripeness-weights',$RipenessWeights)
}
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
& $pythonPath -u @commandArgs
if ($LASTEXITCODE -ne 0) { throw "Pipeline kandidat gagal. Lihat run_status.json di $outputPath" }
Write-Output "Kandidat v2 selesai dijalankan; akurasi lapangan belum terverifikasi. Laporan: $outputPath\laporan.html"
