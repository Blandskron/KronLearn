#!/bin/sh
set -eu

CONFIG_PATH="/usr/share/nginx/html/kroniam-config.json"
ISSUER="${KRONIAM_ISSUER:-http://localhost:8080}"
CLIENT_ID="${KRONIAM_FRONTEND_CLIENT_ID:-}"
RESOURCE="${KRONIAM_RESOURCE:-http://localhost:4200}"
REDIRECT_URI="${KRONIAM_REDIRECT_URI:-http://localhost:4200/auth/callback}"
POST_LOGOUT_URI="${KRONIAM_POST_LOGOUT_REDIRECT_URI:-http://localhost:4200/login}"

cat > "$CONFIG_PATH" <<EOF
{
  "issuer": "$ISSUER",
  "clientId": "$CLIENT_ID",
  "resource": "$RESOURCE",
  "redirectUri": "$REDIRECT_URI",
  "postLogoutRedirectUri": "$POST_LOGOUT_URI"
}
EOF
