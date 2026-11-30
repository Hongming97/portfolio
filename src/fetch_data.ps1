# Downloads Netflix's public engagement data into data/raw/.
# Sources (all public, published by Netflix):
#   Top 10 weekly global data  - https://www.netflix.com/tudum/top10
#   "What We Watched" reports  - https://about.netflix.com/en/news (search "What We Watched")
# Raw files are not committed to the repo; rerun this script to rebuild.

$ErrorActionPreference = 'Stop'
$raw = Join-Path $PSScriptRoot '..\data\raw'
New-Item -ItemType Directory -Force $raw | Out-Null

$files = [ordered]@{
    'all-weeks-global.xlsx' = 'https://www.netflix.com/tudum/top10/data/all-weeks-global.xlsx'
    'wwr_2024H2.xlsx'       = 'https://assets.ctfassets.net/4cd45et68cgf/6XSmoEjBjVMPRtYybT9d1E/8c0b0b2645b8712d5597b0bdbe0d64e2/What_We_Watched_A_Netflix_Engagement_Report_2024Jul-Dec.xlsx'
    'wwr_2025H1.xlsx'       = 'https://assets.ctfassets.net/4cd45et68cgf/mplcXj5ulHDfbCPCr0f0I/5dbb6ec09f03df89706476e380e9b8bd/What_We_Watched_A_Netflix_Engagement_Report_2025Jan-Jun.xlsx'
    'wwr_2025H2.xlsx'       = 'https://assets.ctfassets.net/4cd45et68cgf/2vdDPGLKA0XX2cjF2APJFn/7f1c367b39ed73a6a588751d3c5d0252/What_We_Watched_A_Netflix_Engagement_Report_2025Jul-Dec__6_.xlsx'
    'wwr_2026H1.xlsx'       = 'https://assets.ctfassets.net/4cd45et68cgf/40WGcHJa9vRua31kU6Gbz5/43b15c7fbd6924392fc80e885839e39f/Netflix-s_What_We_Watched_Report_2026Jan-Jun__1_.xlsx'
}

foreach ($name in $files.Keys) {
    Write-Host "Downloading $name"
    Invoke-WebRequest -Uri $files[$name] -OutFile (Join-Path $raw $name) -UseBasicParsing
}
