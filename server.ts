import express from "express";
import path from "path";
import { spawn, execSync } from "child_process";
import { createServer as createViteServer } from "vite";

function resolvePythonCommand(): string {
  if (process.env.PYTHON_CMD) return process.env.PYTHON_CMD;
  const candidates =
    process.platform === "win32" ? ["python", "py"] : ["python3", "python"];
  for (const cmd of candidates) {
    try {
      execSync(cmd + " --version", { stdio: "pipe" });
      return cmd;
    } catch {
      // try next candidate
    }
  }
  throw new Error(
    "Python not found. Install Python 3.10+ and add it to your PATH."
  );
}

// ============================================================================
// FastAPI backend lifecycle
//
// The FastAPI app (backend/api/fastapi_app.py) is the PRIMARY Python backend.
// It is started once as a long-running uvicorn child process, and this Express
// server proxies /api/* and /health* requests to it over HTTP. This replaces
// the previous per-request `python -m backend.api.cli` subprocess spawn.
// ============================================================================

const PYTHON_API_HOST = "127.0.0.1";
const PYTHON_API_PORT = Number(process.env.PYTHON_API_PORT || 8000);
const PYTHON_API_URL = `http://${PYTHON_API_HOST}:${PYTHON_API_PORT}`;

let pythonProcess: ReturnType<typeof spawn> | null = null;

function startPythonBackend(): Promise<void> {
  const cwd = process.cwd();
  const python = resolvePythonCommand();

  pythonProcess = spawn(
    python,
    [
      "-m",
      "uvicorn",
      "backend.api.fastapi_app:app",
      "--host",
      PYTHON_API_HOST,
      "--port",
      String(PYTHON_API_PORT),
    ],
    {
      cwd,
      env: {
        ...process.env,
        SQLITE_DB_PATH:
          process.env.SQLITE_DB_PATH ||
          path.join(cwd, "backend/data/lenny_assistant.db"),
      },
    }
  );

  pythonProcess.stdout.on("data", (data) => {
    process.stdout.write(`[python] ${data}`);
  });
  pythonProcess.stderr.on("data", (data) => {
    process.stderr.write(`[python] ${data}`);
  });
  pythonProcess.on("exit", (code) => {
    console.error(`[python] FastAPI backend exited with code ${code}`);
    pythonProcess = null;
  });
  pythonProcess.on("error", (err) => {
    console.error("[python] Failed to spawn FastAPI backend:", err);
  });

  return waitForPythonBackend();
}

async function waitForPythonBackend(retries = 30, delayMs = 1000): Promise<void> {
  for (let i = 0; i < retries; i++) {
    try {
      const res = await fetch(`${PYTHON_API_URL}/api/health`);
      if (res.ok) {
        console.log(`[python] FastAPI backend ready at ${PYTHON_API_URL}`);
        return;
      }
    } catch {
      // backend not up yet
    }
    await new Promise((r) => setTimeout(r, delayMs));
  }
  throw new Error(
    "FastAPI Python backend failed to become ready. Check that Python deps (fastapi, uvicorn) are installed."
  );
}

// Proxy an incoming Express request to the FastAPI backend and forward its response.
async function proxyToPython(
  req: express.Request,
  res: express.Response
): Promise<void> {
  const target = req.originalUrl;
  try {
    const body =
      req.method === "GET" || req.method === "DELETE"
        ? undefined
        : JSON.stringify(req.body ?? {});

    const upstream = await fetch(`${PYTHON_API_URL}${target}`, {
      method: req.method,
      headers: {
        "Content-Type": "application/json",
        ...(process.env.PYTHON_API_TOKEN
          ? { Authorization: `Bearer ${process.env.PYTHON_API_TOKEN}` }
          : {}),
      },
      body,
    });

    const contentType = upstream.headers.get("content-type") || "application/json";
    const text = await upstream.text();
    res.status(upstream.status);
    res.setHeader("Content-Type", contentType);
    if (contentType.includes("application/json")) {
      try {
        res.json(JSON.parse(text));
      } catch {
        res.send(text);
      }
    } else {
      res.send(text);
    }
  } catch (err: any) {
    console.error("[proxy] FastAPI backend request failed:", err);
    res
      .status(502)
      .json({ error: "Bad Gateway", message: "Python backend unreachable" });
  }
}

async function startServer() {
  const app = express();
  const PORT = 3000;

  app.use(express.json({ limit: "5mb" }));

  // Wait for the Python FastAPI backend before serving traffic.
  try {
    await startPythonBackend();
  } catch (err: any) {
    console.error("Failed to start Python FastAPI backend:", err.message);
    process.exit(1);
  }

  // Health / readiness and API routes proxied to the FastAPI Python backend.
  app.all(["/health", "/health/ready"], (req, res) => proxyToPython(req, res));
  app.all("/api/*", (req, res) => proxyToPython(req, res));

  // Vite middleware for development
  if (process.env.NODE_ENV !== "production") {
    const vite = await createViteServer({
      server: { middlewareMode: true },
      appType: "spa",
    });
    app.use(vite.middlewares);
  } else {
    const distPath = path.join(process.cwd(), "dist");
    app.use(express.static(distPath));
    app.get("*", (req, res) => {
      res.sendFile(path.join(distPath, "index.html"));
    });
  }

  app.listen(PORT, "0.0.0.0", () => {
    console.log(`Lenny Growth Assistant server running on http://0.0.0.0:${PORT}`);
  });

  const shutdown = () => {
    if (pythonProcess && !pythonProcess.killed) {
      pythonProcess.kill();
    }
    process.exit(0);
  };
  process.on("SIGINT", shutdown);
  process.on("SIGTERM", shutdown);
}

startServer();
