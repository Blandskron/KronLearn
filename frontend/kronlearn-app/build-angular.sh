#!/bin/bash
# ============================================================
# 🧩 Script de compilación manual para Angular + Nginx
# ============================================================
# Reproduce la lógica del Dockerfile sin usar contenedores
# ============================================================

set -e  # Detiene el script si hay errores

# --- Variables ---
PROJECT_NAME="kronlearn"
DIST_PATH="dist/$PROJECT_NAME/browser"
NGINX_PATH="/usr/share/nginx/html"

echo "==============================================="
echo "🚀 Iniciando build de Angular (modo producción)"
echo "==============================================="

# --- 1️⃣ Instalar dependencias ---
echo "📦 Instalando dependencias..."
npm ci --legacy-peer-deps

# --- 2️⃣ Compilar proyecto Angular ---
echo "⚙️ Compilando Angular..."
npx ng build --configuration production --ssr=false --prerender=false \
  || npx ng build --configuration production --no-prerender \
  || npx ng build --configuration production

# --- 3️⃣ Ajustar index.html (login → raíz) ---
if [ -f "$DIST_PATH/login/index.html" ]; then
  echo "✅ Copiando index de login a raíz..."
  cp "$DIST_PATH/login/index.html" "$DIST_PATH/index.html"
fi

# --- 4️⃣ Copiar archivos compilados a Nginx ---
echo "📂 Moviendo build a $NGINX_PATH..."
sudo rm -rf $NGINX_PATH/*
sudo cp -r $DIST_PATH/* $NGINX_PATH/

# --- 5️⃣ Reiniciar Nginx ---
echo "🔁 Reiniciando Nginx..."
sudo systemctl restart nginx

echo "✅ Compilación y despliegue completados correctamente."
echo "🌍 Tu aplicación está disponible en http://localhost o tu dominio."
