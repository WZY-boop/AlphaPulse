# Multi-stage build for Vue frontend
FROM node:18-alpine AS builder

# Set working directory
WORKDIR /app

# Copy package files first (for better layer caching)
COPY vue-frontend/package*.json ./

# Install dependencies (supports projects without package-lock.json)
RUN npm install && \
    npm cache clean --force

# Copy source code
COPY vue-frontend/ ./

# Build the application
RUN npm run build && \
    # Remove node_modules and source files to reduce image size
    rm -rf node_modules src

# Production stage with Nginx
FROM nginx:alpine

# Install wget for health check
RUN apk add --no-cache wget && \
    rm -rf /var/cache/apk/*

# Copy built files from builder
COPY --from=builder /app/dist /usr/share/nginx/html

# Copy nginx configuration
COPY docker/vue-frontend/nginx.conf /etc/nginx/conf.d/default.conf

# nginx:alpine already runs as non-root user by default
# Ensure proper permissions for nginx user
RUN chown -R nginx:nginx /usr/share/nginx/html /var/cache/nginx /var/log/nginx /etc/nginx/conf.d

# Expose port
EXPOSE 80

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
  CMD wget --no-verbose --tries=1 --spider http://localhost/ || exit 1

# Start nginx
CMD ["nginx", "-g", "daemon off;"]
