# Production Dockerfile for Lenny Growth Assistant
# Multi-stage build combining Node.js frontend/server runtime and Python 3.10 AI backend

FROM node:20-slim AS builder

WORKDIR /app

# Install dependencies
COPY package.json ./
RUN npm install

# Copy source code and build client bundle
COPY . ./
RUN npm run build

# Production runtime stage
FROM node:20-slim

WORKDIR /app

# Install Python 3, pip, and SQLite
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 \
    python3-pip \
    curl \
    sqlite3 \
    && rm -rf /var/lib/apt/lists/*

# Copy built application and package files
COPY package.json ./
RUN npm install --omit=dev

COPY --from=builder /app/dist ./dist
COPY --from=builder /app/backend ./backend
COPY --from=builder /app/data ./data
COPY --from=builder /app/agent-transcripts ./agent-transcripts
COPY --from=builder /app/server.ts ./server.ts

# Install Python backend runtime dependencies (FastAPI, uvicorn, psycopg2, etc.)
RUN python3 -m pip install --no-cache-dir -r backend/requirements.txt

# Ingest initial podcast transcripts on startup if database is empty
RUN python3 -m backend.data.loader --input agent-transcripts || true

ENV NODE_ENV=production
ENV PORT=3000
# Ensure the Node server locates the correct Python interpreter
ENV PYTHON_CMD=python3
EXPOSE 3000

CMD ["node", "dist/server.cjs"]
