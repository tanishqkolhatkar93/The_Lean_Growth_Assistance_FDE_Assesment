import express from "express";
import path from "path";
import { spawn } from "child_process";
import { createServer as createViteServer } from "vite";

async function startServer() {
  const app = express();
  const PORT = 3000;

  app.use(express.json());

  // Helper to execute Python backend API
  function callPythonApi(
    method: string,
    apiPath: string,
    body: any = {},
    query: any = {}
  ): Promise<{ status: number; body: any }> {
    return new Promise((resolve) => {
      const payload = JSON.stringify({ method, path: apiPath, body, query });
      const pyProcess = spawn("python3", ["-m", "backend.api.cli", payload], {
        cwd: process.cwd(),
        env: {
          ...process.env,
          SQLITE_DB_PATH:
            process.env.SQLITE_DB_PATH ||
            path.join(process.cwd(), "backend/data/lenny_assistant.db"),
        },
      });

      let stdoutData = "";
      let stderrData = "";

      pyProcess.stdout.on("data", (data) => {
        stdoutData += data.toString();
      });

      pyProcess.stderr.on("data", (data) => {
        stderrData += data.toString();
      });

      pyProcess.on("close", (code) => {
        if (code !== 0) {
          console.error("Python API process error stderr:", stderrData);
          return resolve({
            status: 500,
            body: { error: "Python Backend Error", stderr: stderrData },
          });
        }
        try {
          const parsed = JSON.parse(stdoutData.trim());
          resolve({ status: parsed.status || 200, body: parsed.body });
        } catch (err) {
          console.error(
            "Failed to parse Python API stdout:",
            stdoutData,
            "stderr:",
            stderrData
          );
          resolve({
            status: 500,
            body: { error: "Failed to parse backend response", raw: stdoutData },
          });
        }
      });

      pyProcess.on("error", (err) => {
        console.error("Failed to spawn Python process:", err);
        resolve({
          status: 500,
          body: { error: "Failed to spawn Python backend", details: String(err) },
        });
      });
    });
  }

  // Direct Health and Readiness Endpoints
  app.get(["/health", "/health/ready"], async (req, res) => {
    try {
      const result = await callPythonApi(
        "GET",
        req.path,
        {},
        req.query
      );
      res.status(result.status).json(result.body);
    } catch (err: any) {
      res
        .status(500)
        .json({ error: "Internal Server Error", message: err.message });
    }
  });

  // API Routes proxied to Python backend
  app.all("/api/*", async (req, res) => {
    try {
      const result = await callPythonApi(
        req.method,
        req.path,
        req.body,
        req.query
      );
      res.status(result.status).json(result.body);
    } catch (err: any) {
      res
        .status(500)
        .json({ error: "Internal Server Error", message: err.message });
    }
  });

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
}

startServer();
