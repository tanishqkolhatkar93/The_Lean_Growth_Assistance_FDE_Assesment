# Manual UI & Evaluator Test Plan: The Lenny Growth Assistant

This document provides a comprehensive, step-by-step manual test guide for evaluators to verify all capabilities, agent routing, artifact generation, security isolation, and failure recovery.

---

## Pre-Test Setup

1. **Start Ollama (Optional for Local Demo):**
   ```bash
   ollama serve
   ollama pull llama3.2
   ```
2. **Start the Application:**
   ```bash
   # Standalone Development
   npm run dev

   # OR Full Stack with Docker Compose
   docker compose up --build
   ```
3. Open **`http://localhost:3000`** in your browser.

---

## 21-Step Evaluator Test Script

| Step | Action | Expected Result | Pass/Fail |
|---|---|---|---|
| **1. Start Application** | Access `http://localhost:3000` | UI loads immediately with 3-pane layout, Model Selector, and Knowledge Base status badge. | [ ] |
| **2. Create New Chat** | Click `[+ New Chat]` in the sidebar | A new empty session is initialized with prompt suggestion chips. | [ ] |
| **3. Ask Product Question** | Type: *"How did Brian Chesky design Airbnb's product review culture?"* | Fast response arrives with structured synthesis and quote attributions. | [ ] |
| **4. Verify Grounded Answer** | Inspect the green "Grounded in Transcripts" badge above the message | Verification badge is active and quotes reference Brian Chesky's Airbnb discussions. | [ ] |
| **5. Verify Sources** | Click the source citation chips beneath the message | Source drawer/modal opens showing episode title, guest name, timestamp, and relevance %. | [ ] |
| **6. Ask Follow-up** | Type: *"What specific metrics did they track for that?"* | Assistant maintains conversation context and answers within the Airbnb context. | [ ] |
| **7. Verify Session Context** | Check chat stream history | Both user and assistant turns are clearly displayed with timestamps. | [ ] |
| **8. Create Second Session** | Click `[+ New Chat]` and type: *"What is Elena Verna's approach to B2B PLG loops?"* | New session starts with title updated to Elena Verna query. | [ ] |
| **9. Verify Isolation** | Switch back to first session in the sidebar | Session 1 displays only the Brian Chesky conversation; Session 2 remains isolated. | [ ] |
| **10. Switch Model** | Click the Model Selector dropdown in header; select `Gemini 2.5 Flash` or `Ollama (llama3.2)` | Selected provider updates; status indicator reflects current availability (`Ready` / `Offline`). | [ ] |
| **11. Generate Ship30 Essay** | Type: *"Write a Ship 30 for 30 essay on Elena Verna's B2B product-led growth framework."* | Generates a ~1,250-word Atomic Essay with 1-3-1 hook, subheadings, bold metrics, and takeaway. | [ ] |
| **12. Generate Markdown Artifact** | Type: *"Create a markdown comparison table of PLG vs Sales-Led growth based on the podcast."* | Markdown table generates; Artifact Viewer opens on the right side of the screen. | [ ] |
| **13. Generate HTML/CSS Artifact** | Type: *"Generate an interactive HTML product launch checklist card."* | Standalone HTML card generates and renders inside the Artifact Viewer preview pane. | [ ] |
| **14. Verify Artifact Viewer** | Toggle between `Visual Preview` and `Source Code` tabs; click `Copy` | Visual preview renders clean CSS; Source tab shows raw code; clipboard copy confirms success. | [ ] |
| **15. Test Unsafe HTML** | In sandbox, generate or view an artifact with `<script>alert('xss')</script>` or `onclick` | Script tags and event handlers are stripped; empty iframe sandbox blocks any execution. | [ ] |
| **16. Restart Application** | Stop and restart the server (`npm run dev` or `docker compose restart`) | Server reboots cleanly. | [ ] |
| **17. Verify Persistence** | Refresh `http://localhost:3000` | All previous sessions, messages, and generated artifacts are fully restored. | [ ] |
| **18. Stop PostgreSQL** | If running with PostgreSQL, stop the container or set invalid `DATABASE_URL` | System fails gracefully with clear diagnostic message or uses SQLite fallback. | [ ] |
| **19. Verify Graceful DB Error** | Check `/health/ready` endpoint | Endpoint returns structured JSON indicating database degradation without process crash. | [ ] |
| **20. Stop Ollama** | Stop the local Ollama daemon (`killall ollama`) | UI displays clear advisory ("Ollama is unavailable. Start Ollama or switch to Gemini"). | [ ] |
| **21. Empty Retrieval Test** | Ask: *"What is the velocity of light in deep astrophysics?"* | Assistant explicitly responds with "insufficient evidence" without hallucinating. | [ ] |
