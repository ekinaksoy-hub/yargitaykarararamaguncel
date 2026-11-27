$ErrorActionPreference = "Stop"
$klasor = $PSScriptRoot
$server = Join-Path $klasor "server.py"

function Bul-Python {
    foreach ($ad in @("python", "py")) {
        $k = Get-Command $ad -ErrorAction SilentlyContinue
        if ($k) {
            try {
                $yol = & $k.Source -c "import sys;print(sys.executable)" 2>$null
                if ($LASTEXITCODE -eq 0 -and $yol -and (Test-Path $yol)) { return $yol }
            } catch {}
        }
    }
    foreach ($y in @("$env:LOCALAPPDATA\Programs\Python\Python312\python.exe", "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe", "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe")) {
        if (Test-Path $y) { return $y }
    }
    return $null
}

Write-Host ""
Write-Host "=== Yargitay Karar Arama kurulumu ===" -ForegroundColor Cyan

$py = Bul-Python
if (-not $py) {
    Write-Host "Python bulunamadi, kuruluyor (birkac dakika surebilir)..."
    winget install --id Python.Python.3.12 -e --silent --accept-package-agreements --accept-source-agreements
    $py = Bul-Python
}
if (-not $py) {
    Write-Host "Python kurulamadi. python.org/downloads adresinden elle kurun ('Add python.exe to PATH' kutusunu isaretleyin), sonra bu dosyaya tekrar cift tiklayin." -ForegroundColor Red
    exit 1
}
Write-Host "Python bulundu: $py"

Write-Host "Gerekli paketler kuruluyor..."
& $py -m pip install -q -r (Join-Path $klasor "requirements.txt")
if ($LASTEXITCODE -ne 0) { Write-Host "Paket kurulumu basarisiz." -ForegroundColor Red; exit 1 }

# Claude Desktop ayar dosyasi: normal kurulum ve Microsoft Store kurulumu icin olasi konumlar
$adaylar = @("$env:APPDATA\Claude")
Get-ChildItem "$env:LOCALAPPDATA\Packages" -Filter "Claude_*" -Directory -ErrorAction SilentlyContinue | ForEach-Object {
    $adaylar += (Join-Path $_.FullName "LocalCache\Roaming\Claude")
}

$yazilan = 0
foreach ($dir in $adaylar) {
    $ustKlasor = Split-Path $dir -Parent
    if (-not (Test-Path $ustKlasor)) { continue }
    New-Item -ItemType Directory -Force $dir | Out-Null
    $dosya = Join-Path $dir "claude_desktop_config.json"
    if (Test-Path $dosya) {
        Copy-Item $dosya "$dosya.yedek" -Force
        $cfg = Get-Content $dosya -Raw | ConvertFrom-Json
        if (-not $cfg) { $cfg = [pscustomobject]@{} }
    } else {
        $cfg = [pscustomobject]@{}
    }
    if (-not $cfg.PSObject.Properties["mcpServers"]) {
        $cfg | Add-Member -NotePropertyName mcpServers -NotePropertyValue ([pscustomobject]@{})
    }
    $giris = [pscustomobject]@{
        command = $py
        args    = @($server)
        env     = [pscustomobject]@{ MCP_TRANSPORT = "stdio" }
    }
    $cfg.mcpServers | Add-Member -NotePropertyName yargitay -NotePropertyValue $giris -Force
    $cfg | ConvertTo-Json -Depth 10 | Set-Content $dosya -Encoding utf8
    Write-Host "Ayar yazildi: $dosya"
    $yazilan++
}

if ($yazilan -eq 0) {
    Write-Host "Claude Desktop ayar klasoru bulunamadi. Claude Desktop kurulu mu?" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "KURULUM TAMAM." -ForegroundColor Green
Write-Host "Simdi Claude Desktop'u tamamen kapatin (sag alttaki simgeden de Cikis) ve yeniden acin."
Write-Host "Sonra yeni bir sohbette sunu yazin: Yargitay'da `"haksiz fesih`" kararlarini ara"
exit 0
