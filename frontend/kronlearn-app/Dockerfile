# Copyright (c) 2025 Blandskron SpA
# SPDX-License-Identifier: LicenseRef-KRONLEARN-Proprietary

# ===========================================
# Dockerfile para Frontend Service
# Angular 20 SPA + Nginx
# ===========================================

# ===========================================
# Stage 1: Build Angular 20 Application
# ===========================================
FROM node:20-alpine AS build

# Metadata for build stage
LABEL maintainer="KRONLEARN Team"
LABEL service="frontend"
LABEL stage="build"

WORKDIR /app

# Copy package files and install dependencies
COPY package*.json ./
RUN npm ci --legacy-peer-deps

# Copy application source
COPY . .

# Build Angular SPA (without SSR/prerendering)
RUN npx ng build --configuration production --ssr=false --prerender=false \
  || npx ng build --configuration production --no-prerender \
  || npx ng build --configuration production

# Copy login index to root to avoid nginx 302 redirect
RUN cp dist/kronlearn/browser/login/index.html dist/kronlearn/browser/index.html || true

# ===========================================
# Stage 2: Production Nginx Server
# ===========================================
FROM nginx:stable-alpine

# Metadata for production stage
LABEL maintainer="KRONLEARN Team"
LABEL service="frontend"
LABEL version="1.0"

# Remove default nginx static content
RUN rm -rf /usr/share/nginx/html/*

# Copy built Angular application from build stage
COPY --from=build /app/dist/kronlearn/browser /usr/share/nginx/html

# Copy custom nginx configuration
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD wget --quiet --tries=1 --spider http://127.0.0.1:80/ || exit 1

# Expose port
EXPOSE 80

# Run nginx
CMD ["nginx", "-g", "daemon off;"]
