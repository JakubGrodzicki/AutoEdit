<#
.SYNOPSIS
    Instalacja AutoEdit: Python 3.12, ffmpeg, Visual C++, środowisko .venv, pakiety, biblioteki CUDA, modele i test środowiska.

.DESCRIPTION
    Skrypt można uruchamiać wielokrotnie: pomija to, co już jest zainstalowane, a pobieranie modeli wznawia.
    Modele (Whisper large-v3 i polski wav2vec2, razem ok. 4,5 GB) trafiają do standardowego cache Hugging Face
    (%USERPROFILE%\.cache\huggingface\hub), skąd program je wczytuje offline.

.PARAMETER CheckOnly   Tylko sprawdza wymagania i pokazuje plan, niczego nie instaluje.
.PARAMETER SkipModels  Pomija pobieranie modeli.
.PARAMETER SkipTest    Pomija test środowiska i testy jednostkowe na końcu.
.PARAMETER Recreate    Usuwa i tworzy od nowa środowisko .venv.
.PARAMETER LauncherOnly   Tylko buduje AutoEdit.exe (dwuklik zamiast terminala), nic więcej nie instaluje.
.PARAMETER DesktopShortcut   Dodatkowo tworzy skrót AutoEdit na pulpicie.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\install.ps1
#>
[CmdletBinding()]
param(
    [switch]$CheckOnly,
    [switch]$SkipModels,
    [switch]$SkipTest,
    [switch]$Recreate,
    [switch]$LauncherOnly,
    [switch]$DesktopShortcut
)

$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

$TorchVersion = '2.11.0'
$TorchIndex   = 'https://download.pytorch.org/whl/cu128'   # CUDA 12.8; działa na sterownikach z CUDA 12.x i nowszych
$MinComputeCap = 7.5                                        # najstarsza karta z kernelami w PyTorch cu128 (sm_75)
$MinDriver    = 528                                        # najstarszy sterownik NVIDIA z CUDA 12.x (minor version compatibility)
$NeedFreeGB   = 12                                        # torch ok. 3 GB + modele ok. 4,5 GB + zapas
$VenvDir      = Join-Path $PSScriptRoot '.venv'
$VenvPy       = Join-Path $VenvDir 'Scripts\python.exe'

function Step($t) { Write-Host "`n== $t" -ForegroundColor Cyan }
function Ok($t)   { Write-Host "   [OK] $t" -ForegroundColor Green }
function Warn($t) { Write-Host "   [!]  $t" -ForegroundColor Yellow }
function Fail($t) { Write-Host "`nBŁĄD: $t" -ForegroundColor Red; exit 1 }
function Refresh-Path {
    $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User')
}
function Run([string]$Exe, [string[]]$Arguments, [string]$What) {
    & $Exe @Arguments
    if ($LASTEXITCODE -ne 0) { Fail "$What (kod wyjścia $LASTEXITCODE)." }
}
function Find-Python312 {
    try {
        if (Get-Command py -ErrorAction SilentlyContinue) {
            $p = & py -3.12 -c "import sys; print(sys.executable)" 2>$null
            if ($LASTEXITCODE -eq 0 -and $p) { return ($p | Select-Object -First 1).Trim() }
        }
    } catch { }
    $guess = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'
    if (Test-Path $guess) { return $guess }
    return $null
}
function Have-Winget { [bool](Get-Command winget -ErrorAction SilentlyContinue) }

function Build-Launcher {
    # Mały AutoEdit.exe kompilowany wbudowanym w Windows kompilatorem C# (csc.exe z .NET Framework 4, bez instalowania czegokolwiek).
    Step 'Tworzenie AutoEdit.exe (uruchamianie programu dwuklikiem, bez terminala)'
    $csc = Join-Path $env:windir 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
    if (-not (Test-Path $csc)) { $csc = Join-Path $env:windir 'Microsoft.NET\Framework\v4.0.30319\csc.exe' }
    if (-not (Test-Path $csc)) {
        Warn 'Brak kompilatora .NET Framework (csc.exe), więc nie utworzono AutoEdit.exe. Program uruchomisz poleceniem: .venv\Scripts\python.exe -m autoedit.gui'
        return
    }
    $exe = Join-Path $PSScriptRoot 'AutoEdit.exe'
    $cscArgs = @('-nologo', '-target:winexe', '-codepage:65001', "-out:$exe",
                 '-reference:System.Windows.Forms.dll', '-reference:System.Core.dll')
    $ico = Join-Path $PSScriptRoot 'launcher\autoedit.ico'
    if (Test-Path $ico) { $cscArgs += "-win32icon:$ico" }
    $cscArgs += (Join-Path $PSScriptRoot 'launcher\AutoEdit.cs')
    & $csc @cscArgs
    if ($LASTEXITCODE -ne 0) { Fail "Kompilacja AutoEdit.exe nie powiodła się (kod $LASTEXITCODE)." }
    Ok "Utworzono $exe"
    if ($DesktopShortcut) {
        $lnk = Join-Path ([Environment]::GetFolderPath('Desktop')) 'AutoEdit.lnk'
        $sh = (New-Object -ComObject WScript.Shell).CreateShortcut($lnk)
        $sh.TargetPath = $exe
        $sh.WorkingDirectory = $PSScriptRoot
        $sh.IconLocation = $exe
        $sh.Save()
        Ok "Skrót na pulpicie: $lnk"
    }
}

if ($LauncherOnly) { Build-Launcher; exit 0 }

Write-Host "AutoEdit: instalacja" -ForegroundColor White
Write-Host "Folder: $PSScriptRoot"

# ---------------------------------------------------------------- wymagania
Step 'Sprawdzanie wymagań'

$drive = (Get-Item -LiteralPath $PSScriptRoot).PSDrive
$freeGB = [math]::Round($drive.Free / 1GB, 1)
if ($freeGB -lt $NeedFreeGB) { Warn "Wolne miejsce na dysku $($drive.Name): $freeGB GB, zalecane co najmniej $NeedFreeGB GB." }
else { Ok "Miejsce na dysku: $freeGB GB wolne" }

$gpuOk = $false
if (Get-Command nvidia-smi -ErrorAction SilentlyContinue) {
    $gpu = (& nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader 2>$null | Select-Object -First 1)
    if ($gpu) {
        Ok "Karta NVIDIA: $gpu"; $gpuOk = $true
        $drv = ($gpu -split ',')[-1].Trim()
        if ($drv -match '^\d+(\.\d+)?' -and [double]$Matches[0] -lt $MinDriver) {
            Warn "Sterownik NVIDIA $drv jest za stary dla CUDA 12 (wymagany co najmniej $MinDriver). Zaktualizuj go (nvidia.com/drivers), inaczej program użyje CPU."
        }
        $vram = ($gpu -split ',')[1].Trim()
        if ($vram -match '^\d+' -and [int]$Matches[0] -lt 6000) {
            Warn "Karta ma $vram pamięci. Transkrypcja użyje lżejszego trybu int8, a przy mniej niż 3 GB wyrównanie pójdzie na CPU."
        }
        # compute_cap zna dopiero nowszy nvidia-smi; inna odpowiedź niż liczba = nie wiadomo, bez ostrzeżenia.
        $cc = (& nvidia-smi --query-gpu=compute_cap --format=csv,noheader 2>$null | Select-Object -First 1)
        if ("$cc".Trim() -match '^\d+\.\d+$' -and [double]$Matches[0] -lt $MinComputeCap) {
            Warn "Karta ma compute capability $($Matches[0]), a PyTorch z CUDA 12.8 wymaga co najmniej $MinComputeCap (GTX 16xx / RTX 20xx). Transkrypcja pójdzie na GPU, wyrównanie na CPU (wolniej)."
        }
    }
}
if (-not $gpuOk) { Warn 'Nie wykryto karty NVIDIA (nvidia-smi). Program będzie działał na CPU, znacznie wolniej (nagranie godzinne to nawet kilka godzin).' }

# Visual C++ Redistributable: wymagany przez PyTorch i CTranslate2 (bez niego DLL-e nie chcą się załadować).
function Have-VCRedist {
    $k = 'HKLM:\SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64'
    [bool]((Test-Path $k) -and ((Get-ItemProperty $k -ErrorAction SilentlyContinue).Installed -eq 1))
}
$vcOk = Have-VCRedist
if ($vcOk) { Ok 'Visual C++ Redistributable 2015-2022 (x64)' } else { Warn 'Brak Visual C++ Redistributable (zostanie zainstalowany).' }

$py = Find-Python312
if ($py) { Ok "Python 3.12: $py" } else { Warn 'Brak Pythona 3.12 (zostanie zainstalowany przez winget).' }

$ffmpegOk = [bool](Get-Command ffmpeg -ErrorAction SilentlyContinue)
if ($ffmpegOk) { Ok 'ffmpeg w PATH' } else { Warn 'Brak ffmpeg w PATH (zostanie zainstalowany przez winget).' }

if ((-not $py -or -not $ffmpegOk) -and -not (Have-Winget)) {
    Fail 'Brakuje Pythona 3.12 lub ffmpeg, a winget jest niedostępny. Zainstaluj je ręcznie (python.org, ffmpeg.org) i uruchom skrypt ponownie.'
}

if ($CheckOnly) {
    Write-Host "`nTryb -CheckOnly: nic nie zostało zainstalowane." -ForegroundColor Cyan
    exit 0
}

# ---------------------------------------------------------------- Python i ffmpeg
if (-not $py) {
    Step 'Instalacja Pythona 3.12 (tylko dla bieżącego użytkownika)'
    Run 'winget' @('install', '--id', 'Python.Python.3.12', '--scope', 'user', '--silent',
                   '--accept-package-agreements', '--accept-source-agreements') 'Instalacja Pythona przez winget nie powiodła się'
    Refresh-Path
    $py = Find-Python312
    if (-not $py) { Fail 'Python 3.12 został zainstalowany, ale nie można go znaleźć. Uruchom skrypt ponownie w nowym oknie terminala.' }
    Ok "Python 3.12: $py"
}

if (-not $vcOk) {
    Step 'Instalacja Visual C++ Redistributable 2015-2022 (x64)'
    if (Have-Winget) {
        # kod 0 = zainstalowano, -1978335189 = już jest aktualny
        & winget install --id Microsoft.VCRedist.2015+.x64 -e --silent --accept-package-agreements --accept-source-agreements
        if ($LASTEXITCODE -ne 0 -and $LASTEXITCODE -ne -1978335189) {
            Warn "Instalacja Visual C++ Redistributable nie powiodła się (kod $LASTEXITCODE). Pobierz ją z https://aka.ms/vs/17/release/vc_redist.x64.exe, jeśli program zgłosi brak DLL."
        } else { Ok 'Visual C++ Redistributable zainstalowany' }
    } else {
        Warn 'Brak winget: zainstaluj https://aka.ms/vs/17/release/vc_redist.x64.exe ręcznie, jeśli program zgłosi brak DLL.'
    }
}

if (-not $ffmpegOk) {
    Step 'Instalacja ffmpeg'
    Run 'winget' @('install', '--id', 'Gyan.FFmpeg', '-e', '--silent',
                   '--accept-package-agreements', '--accept-source-agreements') 'Instalacja ffmpeg przez winget nie powiodła się'
    Refresh-Path
    if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) {
        Fail 'ffmpeg został zainstalowany, ale nie ma go jeszcze w PATH. Otwórz nowe okno terminala i uruchom skrypt ponownie.'
    }
    Ok 'ffmpeg zainstalowany'
}

# ---------------------------------------------------------------- środowisko wirtualne
Step 'Środowisko wirtualne (.venv)'
if ($Recreate -and (Test-Path $VenvDir)) {
    Remove-Item -LiteralPath $VenvDir -Recurse -Force
    Ok 'Usunięto stare .venv'
}
if (Test-Path $VenvPy) {
    $is312 = & $VenvPy -c "import sys; print(sys.version_info[:2] == (3, 12))"
    if ($is312 -ne 'True') { Fail 'Istniejące .venv nie jest zbudowane na Pythonie 3.12. Uruchom skrypt z parametrem -Recreate.' }
    Ok '.venv już istnieje'
} else {
    Run $py @('-m', 'venv', $VenvDir) 'Tworzenie .venv nie powiodło się'
    Ok 'Utworzono .venv'
}

Step 'Aktualizacja pip'
Run $VenvPy @('-m', 'pip', 'install', '--quiet', '--upgrade', 'pip') 'Aktualizacja pip nie powiodła się'
Ok 'pip aktualny'

Step "PyTorch $TorchVersion z CUDA 12.8 (ok. 3 GB, pierwszy raz może potrwać kilka minut)"
Run $VenvPy @('-m', 'pip', 'install', "torch==$TorchVersion", "torchaudio==$TorchVersion", '--index-url', $TorchIndex) `
    'Instalacja PyTorch nie powiodła się (sprawdź połączenie z internetem i uruchom skrypt ponownie)'
Ok 'PyTorch zainstalowany'

Step 'Pozostałe pakiety (requirements.txt)'
Write-Host '   (pierwsza instalacja pobiera m.in. PySide6 i faster-whisper, może potrwać kilka minut)'
Run $VenvPy @('-m', 'pip', 'install', '--quiet', '-r', (Join-Path $PSScriptRoot 'requirements.txt')) 'Instalacja pakietów nie powiodła się'
Ok 'Pakiety zainstalowane'

# Biblioteki CUDA dla faster-whisper (CTranslate2): cuBLAS 12 i cuDNN 9. Zwykle są już w torch\lib (wheel cu128),
# ale gdy ich tam brak, doinstalowujemy z PyPI. Program sam dodaje te foldery do ścieżki DLL (autoedit\device.py),
# więc nie trzeba instalować CUDA Toolkit ani zmieniać PATH.
Step 'Biblioteki CUDA (cuBLAS 12, cuDNN 9)'
$torchLib = Join-Path $VenvDir 'Lib\site-packages\torch\lib'
$missing = @('cublas64_12.dll', 'cudnn64_9.dll') | Where-Object { -not (Test-Path (Join-Path $torchLib $_)) }
if ($missing) {
    Warn "W torch\lib brak: $($missing -join ', '). Doinstalowuję pakiety nvidia-*."
    Run $VenvPy @('-m', 'pip', 'install', '--quiet', 'nvidia-cublas-cu12', 'nvidia-cudnn-cu12==9.*') 'Instalacja bibliotek CUDA (nvidia-cublas-cu12, nvidia-cudnn-cu12) nie powiodła się'
}
Ok 'cuBLAS 12 i cuDNN 9 dostępne dla programu'

# ---------------------------------------------------------------- modele
if ($SkipModels) {
    Warn 'Pominięto pobieranie modeli (-SkipModels).'
} else {
    Step 'Pobieranie modeli: Whisper large-v3 i polski wav2vec2 (ok. 4,5 GB)'
    Write-Host '   Pobieranie jest ostrożne (jedno połączenie naraz) i wznawia się po przerwaniu.'
    $env:HF_HUB_DISABLE_XET = '1'
    $done = $false
    foreach ($try in 1..3) {
        & $VenvPy (Join-Path $PSScriptRoot 'scripts\download_models.py')
        if ($LASTEXITCODE -eq 0) { $done = $true; break }
        Warn "Próba $try z 3 nie powiodła się."
        if ($try -lt 3) { Start-Sleep -Seconds 10 }
    }
    if (-not $done) { Fail 'Nie udało się pobrać modeli. Sprawdź połączenie i uruchom skrypt ponownie (pobieranie zostanie wznowione).' }
    Ok "Modele w cache: $env:USERPROFILE\.cache\huggingface\hub"
}

# ---------------------------------------------------------------- weryfikacja
if ($SkipTest) {
    Warn 'Pominięto testy (-SkipTest).'
} else {
    Step 'Test środowiska: Whisper i wav2vec2 w jednym procesie (GPU lub CPU)'
    $env:HF_HUB_OFFLINE = '1'
    $env:AUTOEDIT_LANG = 'pl'  # komunikaty instalatora są po polsku, a ostrzeżenie o CPU wyłapujemy po słowie UWAGA
    # Windows PowerShell 5.1 traktuje tekst na stderr (ostrzeżenia torch) jak błąd, więc na czas testu go łagodzimy.
    $ErrorActionPreference = 'Continue'
    $out = & $VenvPy (Join-Path $PSScriptRoot 'scripts\smoke_gpu.py') 2>&1 | ForEach-Object { "$_" } | Out-String
    $smokeExit = $LASTEXITCODE
    $ErrorActionPreference = 'Stop'
    if ($smokeExit -ne 0 -or $out -notmatch '(?m)^OK\s*$') {
        Write-Host $out
        Fail 'Test środowiska nie przeszedł. Sprawdź komunikaty powyżej (sterownik NVIDIA, Visual C++, miejsce na dysku).'
    }
    $dev = ($out -split "`r?`n" | Where-Object { $_ -match '^DEVICE ' } | Select-Object -Last 1)
    if ($dev -match '=cpu') {
        $why = ($out -split "`r?`n" | Where-Object { $_ -match '^UWAGA' } | Select-Object -First 1)
        Warn "Część obliczeń pójdzie na CPU (wolniej): $($dev -replace '^DEVICE ', ''). $why"
    } else {
        Ok (($out -split "`r?`n" | Where-Object { $_ -match 'VRAM' } | Select-Object -First 1))
    }

    Step 'Testy jednostkowe'
    Run $VenvPy @('-m', 'pytest', '-q', 'tests') 'Testy jednostkowe nie przeszły'
}

Build-Launcher

Write-Host "`nGotowe. Uruchom program dwuklikiem w plik AutoEdit.exe (w tym folderze)." -ForegroundColor Green
Write-Host '   Z terminala: .venv\Scripts\python.exe -m autoedit.gui' -ForegroundColor DarkGray
