$ErrorActionPreference = "Stop"

Write-Host "=== KronLearn: Construyendo y levantando ecosistema ===" -ForegroundColor Cyan

# Si el puerto 5432 está ocupado en el host (ej. PostgreSQL local), usar 5433 para el mapeo del host
$portBusy = Test-NetConnection -ComputerName localhost -Port 5432 -InformationLevel Quiet -WarningAction SilentlyContinue
if ($portBusy -and -not $env:POSTGRES_HOST_PORT) {
    $env:POSTGRES_HOST_PORT = "5433"
    Write-Host "Puerto 5432 ocupado en host -> mapeando PostgreSQL de Docker en localhost:5433" -ForegroundColor Yellow
}

docker compose --env-file .env -f deploy/docker-compose.yml up --build -d

Write-Host "Esperando que auth-service responda en http://localhost:8000/health/ ..." -ForegroundColor Cyan
$ready = $false
for ($i = 0; $i -lt 30; $i++) {
    try {
        $resp = Invoke-WebRequest -Uri "http://localhost:8000/health/" -UseBasicParsing -TimeoutSec 2
        if ($resp.StatusCode -eq 200) {
            $ready = $true
            break
        }
    } catch {
        Start-Sleep -Seconds 2
    }
}

if (-not $ready) {
    Write-Warning "auth-service tardó en responder; intentando asegurar superusuario de todas formas..."
}

docker compose --env-file .env -f deploy/docker-compose.yml exec -T auth python manage.py migrate --noinput
docker compose --env-file .env -f deploy/docker-compose.yml exec -T auth python manage.py ensure_superuser

Write-Host ""
Write-Host "=== Listo para probar ===" -ForegroundColor Green
Write-Host "Frontend: http://localhost:4200"
Write-Host "Auth API: http://localhost:8000"
