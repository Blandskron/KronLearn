# ===========================================
# Dockerfile para Frontend Service
# Angular 20 SPA/SSG + Nginx (MIT Open Source)
# ===========================================

# ===========================================
# Stage 1: Build Angular 20 Application
# ===========================================
FROM node:22-alpine AS build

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

# Build Angular production bundle (preserves prerendered landing index.html)
RUN npx ng build --configuration production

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

# Runtime KronIAM OIDC config generator (runs automatically on container start)
COPY docker-entrypoint.d/40-kroniam-config.sh /docker-entrypoint.d/40-kroniam-config.sh
RUN chmod +x /docker-entrypoint.d/40-kroniam-config.sh

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD wget --quiet --tries=1 --spider http://127.0.0.1:80/ || exit 1

# Expose port
EXPOSE 80

# Run nginx
CMD ["nginx", "-g", "daemon off;"]
