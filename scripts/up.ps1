<#
  Levanta KronLearn completo en Docker local con un solo comando:

      npm run up
      (equivale a: powershell -ExecutionPolicy Bypass -File scripts/up.ps1)

  1. Si no existe .env, lo crea desde .env.example y genera los secretos locales
     (claves inter-servicio, cifrado de datos personales y superusuario admin).
     Un .env existente no se sobrescribe: solo se completan las claves vacías
     sin las que la app no funciona.
  2. Construye las imágenes, aplica las migraciones y arranca todos los servicios.
  3. Espera a que cada servicio esté sano y comprueba el frontend y el proxy de APIs.
#>
param(
    # Arranca sin reconstruir las imágenes (más rápido si no cambió el código).
    [switch]$NoBuild,
    # Segundos máximos de espera a que todos los servicios estén sanos.
    [int]$TimeoutSeconds = 240
)

# Los comandos nativos (docker) se validan con $LASTEXITCODE: "Stop" no los detiene en PowerShell 5.1.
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

# Completa NAME=valor solo si la clave falta o está vacía; nunca reemplaza un valor existente.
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

$services = "auth", "profile", "gamification", "levels", "activities", "notifications",
            "evaluation", "curriculum", "certificates", "coaching", "challenges", "ops"
$internalKeys = ($services | ForEach-Object { "${_}:$(New-LocalSecret)" }) -join ","

# Imprescindibles para que la app funcione (puntos, avisos, certificados y acceso de administración).
$filled = @()
if (Set-EnvDefault $lines "INTERNAL_API_KEYS" $internalKeys) { $filled += "INTERNAL_API_KEYS" }
if (Set-EnvDefault $lines "KRONLEARN_ADMIN_USER" "admin_kron") { $filled += "KRONLEARN_ADMIN_USER" }
if (Set-EnvDefault $lines "KRONLEARN_ADMIN_EMAIL" "admin@kronlearn.local") { $filled += "KRONLEARN_ADMIN_EMAIL" }
if (Set-EnvDefault $lines "KRONLEARN_ADMIN_PASSWORD" (New-LocalSecret)) { $filled += "KRONLEARN_ADMIN_PASSWORD" }

# Cifrado y seudónimos: solo en un .env nuevo. En uno existente cambiarlos alteraría los datos ya guardados.
if ($isNewEnv) {
    foreach ($name in "SECRET_KEY", "PII_ENCRYPTION_KEY", "PII_PSEUDONYM_SALT", "CERT_SIGNING_SECRET") {
        if (Set-EnvDefault $lines $name (New-LocalSecret)) { $filled += $name }
    }
}

if ($isNewEnv -or $filled.Count -gt 0) {
    [IO.File]::WriteAllLines($envPath, $lines, (New-Object Text.UTF8Encoding $false))
}
if ($filled.Count -gt 0) {
    Write-Host "    Generadas en .env: $($filled -join ', ')" -ForegroundColor DarkGray
}

# --- 3. Construir y arrancar ---------------------------------------------------
$upArgs = $compose + @("up", "-d", "--remove-orphans")
if ($NoBuild) {
    Write-Step "Arrancando servicios (sin reconstruir imágenes)"
} else {
    Write-Step "Construyendo imágenes y arrancando servicios (la primera vez tarda varios minutos)"
    $upArgs += "--build"
}
docker @upArgs
if ($LASTEXITCODE -ne 0) { Stop-WithError "docker compose up falló. Revisa el error de arriba." }

# --- 4. Esperar a que todo esté sano ------------------------------------------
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

# --- 5. Comprobación final a través del proxy del frontend ------------------
Write-Step "Comprobando el frontend y el proxy de APIs"
foreach ($url in "http://localhost:4200/", "http://localhost:4200/api/auth/health") {
    try {
        $null = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 10
    } catch {
        Stop-WithError "No responde $url ($($_.Exception.Message))"
    }
}

$adminUser = ($lines | Where-Object { $_ -match '^\s*KRONLEARN_ADMIN_USER\s*=' } | Select-Object -First 1) -replace '^[^=]*=', ''
Write-Host ""
Write-Host "=== KronLearn está listo ===" -ForegroundColor Green
Write-Host "  Aplicación:     http://localhost:4200"
Write-Host "  Administrador:  $adminUser (contraseña en .env, KRONLEARN_ADMIN_PASSWORD)"
Write-Host "  Logs:           npm run logs"
Write-Host "  Detener:        npm run down"
