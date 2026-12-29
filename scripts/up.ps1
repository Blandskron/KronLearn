<#
  Levanta KronLearn completo en Docker local con un solo comando:

      npm run up
      (equivale a: powershell -ExecutionPolicy Bypass -File scripts/up.ps1)

  1. Si no existe .env, lo crea desde .env.example y genera los secretos locales
     (claves inter-servicio, cifrado de datos personales y firma de certificados).
     Un .env existente no se sobrescribe: solo se completan las claves vacías.
  2. Arranca KronIAM (blandskron/kroniam:1.1.0), registra kroniam/app.toml y
     sincroniza KRONIAM_FRONTEND_CLIENT_ID, KRONIAM_API_CLIENT_ID y
     KRONIAM_API_CLIENT_SECRET en .env (y kroniam/app.env).
  3. Construye las imágenes, aplica las migraciones y arranca todos los servicios.
  4. Espera a que cada servicio esté sano y comprueba el frontend y KronIAM.
#>
param(
    # Arranca sin reconstruir las imágenes (más rápido si no cambió el código).
    [switch]$NoBuild,
    # Correo del propietario de KronIAM (solo necesario en el primer arranque).
    [string]$AdminEmail = "admin@kronlearn.local",
    # Segundos máximos de espera a que todos los servicios estén sanos.
    [int]$TimeoutSeconds = 240
)

$ErrorActionPreference = "Continue"
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root
$compose = @("compose", "--env-file", ".env", "-f", "deploy/docker-compose.yml")

function Write-Step([string]$message) { Write-Host "==> $message" -ForegroundColor Cyan }
function Stop-WithError([string]$message) {
    Write-Host ""
    Write-Host "ERROR: $message" -ForegroundColor Red
    exit 1
}
function New-LocalSecret {
    $bytes = New-Object byte[] 32
    [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
    return [Convert]::ToBase64String($bytes).TrimEnd('=').Replace('+', '-').Replace('/', '_')
}

function Set-EnvDefault([System.Collections.Generic.List[string]]$lines, [string]$name, [string]$value) {
    for ($i = 0; $i -lt $lines.Count; $i++) {
        if ($lines[$i] -match "^\s*$name\s*=(.*)$") {
            if ($Matches[1].Trim()) { return $false }
            $lines[$i] = "$name=$value"
            return $true
        }
    }
    $lines.Add("$name=$value")
    return $true
}

function Set-EnvValue([System.Collections.Generic.List[string]]$lines, [string]$name, [string]$value) {
    for ($i = 0; $i -lt $lines.Count; $i++) {
        if ($lines[$i] -match "^\s*$name\s*=") {
            $lines[$i] = "$name=$value"
            return
        }
    }
    $lines.Add("$name=$value")
}

# --- 1. Docker ---------------------------------------------------------------
Write-Step "Comprobando Docker"
docker info *> $null
if ($LASTEXITCODE -ne 0) { Stop-WithError "Docker no responde. Abre Docker Desktop y vuelve a ejecutar 'npm run up'." }

# --- 2. Variables de entorno -------------------------------------------------
$envPath = Join-Path $root ".env"
$isNewEnv = -not (Test-Path $envPath)
if ($isNewEnv) {
    Write-Step "Creando .env desde .env.example con secretos locales nuevos"
    $lines = [System.Collections.Generic.List[string]](Get-Content (Join-Path $root ".env.example") -Encoding UTF8)
} else {
    Write-Step "Usando el .env existente"
    $lines = [System.Collections.Generic.List[string]](Get-Content $envPath -Encoding UTF8)
}

$services = "profile", "gamification", "levels", "activities", "notifications",
            "evaluation", "curriculum", "certificates", "coaching", "challenges", "ops"
$internalKeys = ($services | ForEach-Object { "${_}:$(New-LocalSecret)" }) -join ","

$filled = @()
if (Set-EnvDefault $lines "INTERNAL_API_KEYS" $internalKeys) { $filled += "INTERNAL_API_KEYS" }
if ($isNewEnv) {
    foreach ($name in "PII_ENCRYPTION_KEY", "PII_PSEUDONYM_SALT", "CERT_SIGNING_SECRET") {
        if (Set-EnvDefault $lines $name (New-LocalSecret)) { $filled += $name }
    }
}
if ($isNewEnv -or $filled.Count -gt 0) {
    [IO.File]::WriteAllLines($envPath, $lines, (New-Object Text.UTF8Encoding $false))
}

# --- 3. Arrancar y registrar aplicación en KronIAM ---------------------------
Write-Step "Arrancando Mailpit y KronIAM (blandskron/kroniam:1.1.0) y registrando KronLearn"
docker @compose up -d --wait mailpit kroniam
if ($LASTEXITCODE -ne 0) { Stop-WithError "No se pudo arrancar Mailpit o KronIAM." }

$prepOutput = docker @compose exec -T kroniam sh /kit/preparar.sh $AdminEmail
if ($LASTEXITCODE -ne 0) { Stop-WithError "Falló el registro de KronLearn en KronIAM." }

$appEnvText = ($prepOutput -join "`n") + "`n"
[IO.File]::WriteAllText((Join-Path $root "kroniam\app.env"), $appEnvText, (New-Object Text.UTF8Encoding $false))

foreach ($line in $prepOutput) {
    if ($line -match '^(KRONIAM_(?:ISSUER|SERVER_URL|FRONTEND_CLIENT_ID|API_CLIENT_ID|API_CLIENT_SECRET|SVC_[A-Z_]+_CLIENT_(?:ID|SECRET)))=(.*)$') {
        Set-EnvValue $lines $Matches[1] $Matches[2]
    }
}
[IO.File]::WriteAllLines($envPath, $lines, (New-Object Text.UTF8Encoding $false))

# --- 4. Construir y arrancar el ecosistema -----------------------------------
$upArgs = $compose + @("up", "-d", "--remove-orphans")
if ($NoBuild) {
    Write-Step "Arrancando servicios (sin reconstruir imágenes)"
} else {
    Write-Step "Construyendo imágenes y arrancando servicios (la primera vez tarda varios minutos)"
    $upArgs += "--build"
}
docker @upArgs
if ($LASTEXITCODE -ne 0) { Stop-WithError "docker compose up falló. Revisa el error de arriba." }

# --- 5. Esperar a que todo esté sano -----------------------------------------
Write-Step "Esperando a que todos los servicios estén sanos (máximo $TimeoutSeconds s)"
$deadline = (Get-Date).AddSeconds($TimeoutSeconds)
$pending = @()
do {
    Start-Sleep -Seconds 3
    $rows = docker @compose ps -a --format "{{.Service}}|{{.State}}|{{.Status}}"
    $pending = @()
    foreach ($row in $rows) {
        $service, $state, $status = $row -split '\|', 3
        if ($service -eq "db-migrate") {
            if ($state -eq "exited" -and $status -notmatch "Exited \(0\)") {
                Stop-WithError "Las migraciones fallaron. Revisa: docker $($compose -join ' ') logs db-migrate"
            }
            continue
        }
        if ($state -eq "exited" -or $state -eq "dead") {
            Stop-WithError "El servicio '$service' se detuvo. Revisa: docker $($compose -join ' ') logs $service"
        }
        if ($state -ne "running" -or $status -match "starting|unhealthy") { $pending += $service }
    }
} while ($pending.Count -gt 0 -and (Get-Date) -lt $deadline)

if ($pending.Count -gt 0) {
    Stop-WithError "Siguen sin estar sanos: $($pending -join ', '). Revisa: docker $($compose -join ' ') logs <servicio>"
}

# --- 6. Comprobación final ---------------------------------------------------
Write-Step "Comprobando el frontend y KronIAM"
foreach ($url in "http://localhost:4200/", "http://localhost:8080/health/ready") {
    try {
        $null = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 10
    } catch {
        Stop-WithError "No responde $url ($($_.Exception.Message))"
    }
}

Write-Host ""
Write-Host "=== KronLearn está listo ===" -ForegroundColor Green
Write-Host "  Aplicación:          http://localhost:4200"
Write-Host "  Bandeja correo dev:  http://localhost:8025"
Write-Host "  Consola KronIAM:     http://localhost:8080"
Write-Host "  Logs:                npm run logs"
Write-Host "  Detener:             npm run down"
Write-Host "  (Si fue el primer arranque de KronIAM, revisa el enlace de contraseña mostrado arriba.)"
