$ErrorActionPreference = 'Stop'

$ServiceName = $env:SERVICE_NAME
if ([string]::IsNullOrWhiteSpace($ServiceName)) { $ServiceName = 'XMTradeBot' }

function Find-Nssm {
    $cmd = Get-Command nssm -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }

    $candidates = @(
        'C:\nssm\win64\nssm.exe',
        'C:\nssm\nssm.exe',
        'C:\Program Files\nssm\win64\nssm.exe',
        'C:\Program Files\nssm\nssm.exe'
    )

    foreach ($p in $candidates) {
        if (Test-Path $p) { return $p }
    }

    $drives = Get-PSDrive -PSProvider FileSystem | Select-Object -ExpandProperty Root
    foreach ($d in $drives) {
        $paths = @(
            (Join-Path $d 'nssm\win64\nssm.exe'),
            (Join-Path $d 'nssm\nssm.exe')
        )
        foreach ($p in $paths) {
            if (Test-Path $p) { return $p }
        }
    }

    throw 'nssm.exe not found. Install NSSM and/or add it to PATH.'
}

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RepoRoot = Resolve-Path (Join-Path $ScriptDir '..')

$TradePy = Join-Path $RepoRoot 'metatrader\trade.py'
if (!(Test-Path $TradePy)) { throw "trade.py not found at: $TradePy" }

$PythonExe = Join-Path $RepoRoot 'venv\Scripts\python.exe'
if (!(Test-Path $PythonExe)) {
    $PythonExe = Join-Path $RepoRoot 'venv\Scripts\python'
}
if (!(Test-Path $PythonExe)) { throw "venv python not found at: $PythonExe" }

$Nssm = Find-Nssm

$JWT_SECRET = $env:JWT_SECRET
if ([string]::IsNullOrWhiteSpace($JWT_SECRET)) {
    throw 'JWT_SECRET env var is required. Set it before running this script.'
}

$AUTO_START_BOT = $env:AUTO_START_BOT
if ([string]::IsNullOrWhiteSpace($AUTO_START_BOT)) { $AUTO_START_BOT = '1' }

$CORS_ORIGINS = $env:CORS_ORIGINS
if ([string]::IsNullOrWhiteSpace($CORS_ORIGINS)) { $CORS_ORIGINS = '*' }

$DATABASE_URL = $env:DATABASE_URL
if ([string]::IsNullOrWhiteSpace($DATABASE_URL)) { $DATABASE_URL = '' }

$EnvBlock = "AUTO_START_BOT=$AUTO_START_BOT`r`nJWT_SECRET=$JWT_SECRET`r`nCORS_ORIGINS=$CORS_ORIGINS"
if (-not [string]::IsNullOrWhiteSpace($DATABASE_URL)) {
    $EnvBlock = "$EnvBlock`r`nDATABASE_URL=$DATABASE_URL"
}

$existing = Get-Service -Name $ServiceName -ErrorAction SilentlyContinue
if ($existing) {
    & $Nssm stop $ServiceName | Out-Null
    & $Nssm remove $ServiceName confirm | Out-Null
    Start-Sleep -Seconds 1
}

& $Nssm install $ServiceName $PythonExe $TradePy | Out-Null
& $Nssm set $ServiceName AppDirectory $RepoRoot | Out-Null
& $Nssm set $ServiceName AppStdout (Join-Path $RepoRoot 'logs\service_stdout.log') | Out-Null
& $Nssm set $ServiceName AppStderr (Join-Path $RepoRoot 'logs\service_stderr.log') | Out-Null
& $Nssm set $ServiceName AppRotateFiles 1 | Out-Null
& $Nssm set $ServiceName AppRotateOnline 1 | Out-Null
& $Nssm set $ServiceName AppRotateSeconds 86400 | Out-Null
& $Nssm set $ServiceName AppRotateBytes 10485760 | Out-Null
& $Nssm set $ServiceName Start SERVICE_AUTO_START | Out-Null
& $Nssm set $ServiceName AppEnvironmentExtra $EnvBlock | Out-Null

$logsDir = Join-Path $RepoRoot 'logs'
if (!(Test-Path $logsDir)) { New-Item -ItemType Directory -Path $logsDir | Out-Null }

& $Nssm start $ServiceName | Out-Null
Get-Service -Name $ServiceName
