# Small official Node.js 20 image based on Alpine Linux
FROM node:20-alpine
# Run Node and Express in production mode
ENV NODE_ENV=production
# Folder inside the image where the app lives
WORKDIR /app
# Copy only the package files first, so Docker can cache the install layer
COPY package.json package-lock.json ./
# Install the exact locked versions, without test tools (jest, supertest)
RUN npm ci --omit=dev && npm cache clean --force
# Copy the application code and the Job / CronJob scripts
COPY src ./src
COPY scripts ./scripts
# Version label, given at build time: docker build --build-arg APP_VERSION=v1
ARG APP_VERSION=dev
# Keep the version in the image so the page can show it
ENV APP_VERSION=$APP_VERSION
# Run as the built-in non-root user (id 1000), for security
USER 1000
# Document the port the app listens on
EXPOSE 3000
# Health check used by plain Docker (Kubernetes uses its own probes instead)
HEALTHCHECK --interval=10s --timeout=3s --start-period=5s --retries=3 CMD wget -q -O /dev/null http://127.0.0.1:3000/healthz || exit 1
# Start the app directly with node, so it receives stop signals
CMD ["node", "src/server.js"]
