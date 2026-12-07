# Rasterize all GhostDriver Midterm Defense SVG diagrams, charts, and placeholder cards
# into crisp 2x high-DPI PNG images using headless Microsoft Edge or Google Chrome.

$ErrorActionPreference = "Stop"
$browser = "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
if (-not (Test-Path $browser)) {
    $browser = "C:\Program Files\Google\Chrome\Application\chrome.exe"
}
if (-not (Test-Path $browser)) {
    throw "Neither Edge nor Chrome found for SVG rasterization."
}

$base = "c:\Users\DELL\OneDrive\Desktop\Major\Ghost_Driver_Midterm_Defense"
$tmpDir = Join-Path $env:TEMP "ghostdriver_svg_render"
$profDir = Join-Path $tmpDir "profile"
New-Item -ItemType Directory -Force -Path $tmpDir, $profDir | Out-Null

$jobs = @(
    @{ Src = "$base\Diagrams\Source\fig01_system_architecture.svg";       Dst = "$base\Diagrams\Rendered\fig01_system_architecture.png" },
    @{ Src = "$base\Diagrams\Source\fig02_concurrency_threading.svg";     Dst = "$base\Diagrams\Rendered\fig02_concurrency_threading.png" },
    @{ Src = "$base\Diagrams\Source\fig03_webrtc_control_sequence.svg";   Dst = "$base\Diagrams\Rendered\fig03_webrtc_control_sequence.png" },
    @{ Src = "$base\Diagrams\Source\fig04_driving_authority_fsm.svg";     Dst = "$base\Diagrams\Rendered\fig04_driving_authority_fsm.png" },
    @{ Src = "$base\Diagrams\Source\fig05_causal_prediction_pipeline.svg";Dst = "$base\Diagrams\Rendered\fig05_causal_prediction_pipeline.png" },
    @{ Src = "$base\Diagrams\Source\fig06_raft_small_architecture.svg";   Dst = "$base\Diagrams\Rendered\fig06_raft_small_architecture.png" },
    @{ Src = "$base\Diagrams\Source\fig07_safety_watchdogs_defense.svg";  Dst = "$base\Diagrams\Rendered\fig07_safety_watchdogs_defense.png" },
    @{ Src = "$base\Diagrams\Source\fig08_scenario_hazard_geometry.svg";  Dst = "$base\Diagrams\Rendered\fig08_scenario_hazard_geometry.png" },
    @{ Src = "$base\Diagrams\Source\fig09_gantt_roadmap.svg";             Dst = "$base\Diagrams\Rendered\fig09_gantt_roadmap.png" },
    @{ Src = "$base\Diagrams\Source\fig14_raft_amp_fallback_fsm.svg";     Dst = "$base\Diagrams\Rendered\fig14_raft_amp_fallback_fsm.png" },
    @{ Src = "$base\Report_Assets\Model_Visualizations\fig10_yolo_training_curves.svg"; Dst = "$base\Report_Assets\Model_Visualizations\fig10_yolo_training_curves.png" },
    @{ Src = "$base\Report_Assets\Model_Visualizations\fig14_raft_amp_fallback_fsm.svg"; Dst = "$base\Report_Assets\Model_Visualizations\fig14_raft_amp_fallback_fsm.png" },
    @{ Src = "$base\Report_Assets\Graphs\fig11_sudip_work_damping_ablation.svg"; Dst = "$base\Report_Assets\Graphs\fig11_sudip_work_damping_ablation.png" },
    @{ Src = "$base\Report_Assets\Graphs\fig12_sudip_work_eval5000_weather.svg"; Dst = "$base\Report_Assets\Graphs\fig12_sudip_work_eval5000_weather.png" },
    @{ Src = "$base\Report_Assets\Graphs\fig15_midterm_progress_summary.svg";    Dst = "$base\Report_Assets\Graphs\fig15_midterm_progress_summary.png" },
    @{ Src = "$base\Report_Assets\Placeholders\placeholder_p1.svg";       Dst = "$base\Report_Assets\Placeholders\placeholder_p1.png" },
    @{ Src = "$base\Report_Assets\Placeholders\placeholder_p2.svg";       Dst = "$base\Report_Assets\Placeholders\placeholder_p2.png" },
    @{ Src = "$base\Report_Assets\Placeholders\placeholder_p3.svg";       Dst = "$base\Report_Assets\Placeholders\placeholder_p3.png" },
    @{ Src = "$base\Report_Assets\Placeholders\placeholder_p4.svg";       Dst = "$base\Report_Assets\Placeholders\placeholder_p4.png" },
    @{ Src = "$base\Report_Assets\Placeholders\placeholder_p5.svg";       Dst = "$base\Report_Assets\Placeholders\placeholder_p5.png" }
)

foreach ($job in $jobs) {
    $svgText = Get-Content -Raw -Path $job.Src -Encoding UTF8
    $wMatch = [regex]::Match($svgText, 'width="(\d+)"')
    $hMatch = [regex]::Match($svgText, 'height="(\d+)"')
    $w = [int]$wMatch.Groups[1].Value
    $h = [int]$hMatch.Groups[1].Value

    $htmlPath = Join-Path $tmpDir "$([IO.Path]::GetFileNameWithoutExtension($job.Dst)).html"
    $html = "<!DOCTYPE html><html><head><meta charset='utf-8'><style>html,body{margin:0;padding:0;background:#fff;overflow:hidden;width:${w}px;height:${h}px;}</style></head><body>$svgText</body></html>"
    Set-Content -Path $htmlPath -Value $html -Encoding UTF8

    if (Test-Path $job.Dst) { Remove-Item $job.Dst -Force }
    $uri = "file:///" + ($htmlPath -replace '\\', '/')
    $argStr = "--headless --disable-gpu --hide-scrollbars --no-first-run --user-data-dir=`"$profDir`" --window-size=$w,$h --force-device-scale-factor=2 --screenshot=`"$($job.Dst)`" `"$uri`""
    $p = Start-Process -FilePath $browser -ArgumentList $argStr -Wait -PassThru -NoNewWindow
    if (Test-Path $job.Dst) {
        Write-Output "OK: $([IO.Path]::GetFileName($job.Dst)) ($w x $h @2x, $((Get-Item $job.Dst).Length) bytes)"
    } else {
        Write-Error "FAILED (exit $($p.ExitCode)) to render $($job.Dst)"
    }
}
