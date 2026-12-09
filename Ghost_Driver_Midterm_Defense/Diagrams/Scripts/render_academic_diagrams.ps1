$ErrorActionPreference = "Stop"

$edge = "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
if (-not (Test-Path $edge)) {
    $edge = "C:\Program Files\Microsoft\Edge\Application\msedge.exe"
}
if (-not (Test-Path $edge)) {
    throw "Microsoft Edge not found for headless SVG rasterization."
}

$root = "c:\Users\DELL\OneDrive\Desktop\Major\Ghost_Driver_Midterm_Defense"
$svgDir = Join-Path $root "Diagrams\Rendered\SVG"
$pngDir = Join-Path $root "Diagrams\Rendered\PNG"
$phDir  = Join-Path $root "Report_Assets\Placeholders"
New-Item -ItemType Directory -Force -Path $pngDir | Out-Null

function Render-SvgFile([string]$svgPath, [string]$pngPath) {
    $content = Get-Content -Raw -Encoding UTF8 $svgPath
    $w = 1100; $h = 700
    if ($content -match 'viewBox="0 0 (\d+) (\d+)"') {
        $w = [int]$Matches[1]
        $h = [int]$Matches[2]
    }
    $uri = "file:///" + ($svgPath -replace '\\','/')
    $tmpDir = Join-Path $env:TEMP ("edge_svg_" + [System.Guid]::NewGuid().ToString("N"))
    New-Item -ItemType Directory -Force -Path $tmpDir | Out-Null
    try {
        $args = @(
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--hide-scrollbars",
            "--force-device-scale-factor=2",
            "--window-size=$w,$h",
            "--user-data-dir=$tmpDir",
            "--screenshot=$pngPath",
            $uri
        )
        $proc = Start-Process -FilePath $edge -ArgumentList $args -Wait -PassThru -WindowStyle Hidden
        if ($proc.ExitCode -ne 0 -or -not (Test-Path $pngPath)) {
            throw "Failed to render $svgPath (exit $($proc.ExitCode))"
        }
        Write-Host ("Rendered {0} ({1}x{2} @2x -> {3} B)" -f (Split-Path $pngPath -Leaf), $w, $h, (Get-Item $pngPath).Length)
    } finally {
        Remove-Item $tmpDir -Recurse -Force -ErrorAction SilentlyContinue
    }
}

Get-ChildItem $svgDir -Filter "*.svg" | Sort-Object Name | ForEach-Object {
    $outPng = Join-Path $pngDir ($_.BaseName + ".png")
    Render-SvgFile $_.FullName $outPng
}

Get-ChildItem $phDir -Filter "placeholder_p*.svg" | Sort-Object Name | ForEach-Object {
    $outPng = Join-Path $phDir ($_.BaseName + ".png")
    Render-SvgFile $_.FullName $outPng
}

Write-Host "All academic diagrams and placeholders rasterized cleanly."
