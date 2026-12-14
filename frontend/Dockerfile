# Stage 1: Build Angular production bundle
FROM node:24-alpine AS builder

WORKDIR /app

# Install dependencies with clean lockfile caching
COPY package.json package-lock.json ./
RUN npm ci

# Copy application source
COPY angular.json tsconfig.json tsconfig.app.json tsconfig.spec.json ./
COPY public ./public
COPY src ./src

# Allow overriding API base URL at build time (defaults to local Docker backend)
ARG API_BASE_URL=http://127.0.0.1:5000
RUN node -e "const fs = require('fs'); const url = process.env.API_BASE_URL || 'http://127.0.0.1:5000'; fs.writeFileSync('src/environments/environment.ts', 'export const environment = {\n  production: true,\n  apiBaseUrl: ' + JSON.stringify(url) + ',\n} as const;\n');"

ENV CI=true \
    NG_CLI_ANALYTICS=false

RUN npm run build

# Stage 2: Serve static SPA with Nginx
FROM nginx:1.27-alpine AS runtime

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=builder /app/dist/frontend/browser /usr/share/nginx/html

EXPOSE 80

HEALTHCHECK --interval=15s --timeout=5s --start-period=5s --retries=3 \
  CMD wget -q --spider http://127.0.0.1:80/ || exit 1

CMD ["nginx", "-g", "daemon off;"]
