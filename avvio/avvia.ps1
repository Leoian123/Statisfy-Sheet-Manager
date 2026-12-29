# STATISFY in produzione su questo PC (D726-T, docs/DEPLOY.md). Solo caratteri ASCII: lo legge PowerShell 5.1.
#
#   .\avvio\avvia.ps1                        copia il database, compila l'interfaccia, avvia il server
#   .\avvio\avvia.ps1 -CreaMaster nome       crea il Master (la prima volta), senza avviare
#   .\avvio\avvia.ps1 -CopiaIn "D:\Copie"    mette ogni copia anche li' (un altro disco, una cartella sincronizzata)
#
# Il server ascolta solo su questo PC: dall'esterno ci si arriva con il tunnel.
param(
    [string]$Dati = (Join-Path $env:USERPROFILE 'StatisfyDati'),
    [int]$Porta = 8010,
    [string]$CopiaIn = '',
    [string]$CreaMaster = '',
    [switch]$Forza
)
$ErrorActionPreference = 'Stop'
$radice = Split-Path -Parent $PSScriptRoot
$backend = Join-Path $radice 'backend'
$python = Join-Path $backend '.venv\Scripts\python.exe'

function Stop-SeFallito([string]$cosa) {
    if ($LASTEXITCODE -ne 0) { throw "$cosa non riuscito (codice $LASTEXITCODE): il server non parte." }
}

if (-not (Test-Path -LiteralPath $python)) { throw "Manca l'ambiente Python: $python (vedi README.md, Primo avvio)." }
$Dati = [IO.Path]::GetFullPath($Dati)
if (($Dati.TrimEnd('\') + '\').StartsWith($radice.TrimEnd('\') + '\', [StringComparison]::OrdinalIgnoreCase)) {
    throw "I dati veri stanno fuori dalla cartella del programma: scegli un'altra cartella per -Dati."
}

# All'avvio le revisioni su disco arrivano sul database: un lavoro a meta' non deve toccare i dati veri
$sospese = @(git -C $radice status --porcelain -- backend frontend)
Stop-SeFallito 'Il controllo dei file modificati'
if ($sospese.Count -gt 0 -and -not $Forza) {
    throw "Ci sono modifiche non salvate in un commit in backend o frontend. Salvale, o aggiungi -Forza.`n$($sospese -join "`n")"
}

New-Item -ItemType Directory -Force -Path $Dati | Out-Null
$db = Join-Path $Dati 'statisfy.db'
$env:STATISFY_ENV = 'production'
$env:STATISFY_DB_URL = 'sqlite:///' + $db.Replace('\', '/')
$env:STATISFY_SECRET_FILE = Join-Path $Dati 'chiave_segreta'
$env:PYTHONIOENCODING = 'utf-8'
# Impostazioni di sviluppo rimaste nel terminale: qui non valgono
foreach ($v in 'STATISFY_SECRET', 'STATISFY_CORS_ORIGINS', 'STATISFY_FRONTEND_DIST', 'STATISFY_BCRYPT_ROUNDS') {
    Remove-Item -Path "Env:$v" -ErrorAction SilentlyContinue
}

Push-Location $backend
try {
    if (Test-Path -LiteralPath $db) {
        $cartelle = @((Join-Path $Dati 'copie'))
        if ($CopiaIn) { $cartelle += $CopiaIn }
        & $python -m scripts.copia_db $db @cartelle
        Stop-SeFallito 'La copia di sicurezza'
    }
    if ($CreaMaster) {
        & $python -m migrations
        Stop-SeFallito 'La preparazione del database'
        & $python -m app.users create $CreaMaster --role master
        Stop-SeFallito 'La creazione del Master'
        return
    }
    npm --prefix (Join-Path $radice 'frontend') run build
    Stop-SeFallito "La compilazione dell'interfaccia"
    Write-Host "STATISFY: http://127.0.0.1:$Porta   dati: $Dati   (Ctrl+C per fermare)"
    & $python -m uvicorn app.main:app --host 127.0.0.1 --port $Porta --workers 1 --proxy-headers
}
finally { Pop-Location }
