# The Lenny Growth Assistant — UI/UX Design System

## 1. Design Philosophy & Aesthetic Guidelines

The Lenny Growth Assistant is crafted as an executive-grade operational workspace tailored for product managers, growth leaders, and founders.

### Core Visual Principles:
- **Sophisticated Neutral Atmosphere:** Clean off-white canvas (`#f9fafb`) with high-contrast typography, subtle warm slate borders (`#e5e7eb`), and crisp visual depth.
- **Strict Anti-Slop Discipline:** No generic purple-to-blue gradients, no neon glowing drop shadows, no nested cards inside cards, and no distracting decorative filler.
- **Clarity & Evidence First:** Grounded answers, interactive cited episode tags, and rendered artifacts share visual prominence without cluttering the composer.
- **Mathematical Spacing:** Predictable container padding (16–24px), proportional button geometry (`px = 2 * py`), and responsive flex-flow docking.

---

## 2. Interface Layout & Responsive Breakpoints

### 2.1 Three-Pane Desktop Architecture
```text
┌──────────────────────────────────────────────────────────────────────────────────────────┐
│ Header: Assistant Brand, Knowledge Base Status Indicator, Active Model Selector Dropdown │
├────────────────────────┬───────────────────────────────────┬─────────────────────────────┤
│ Session Drawer         │ Main Conversation Thread          │ Secure Artifact Panel       │
│ (260px Fixed)          │ (Flexible Core Stream)            │ (38% Split-Pane Dock)       │
│                        │                                   │                             │
│ • [+ New Chat]         │ [User Message]                    │ [Preview] [Source] [Copy]   │
│ • Search Filter        │                                   │                             │
│ • Recent Sessions List │ [Lenny Growth Assistant Answer]   │ ┌─────────────────────────┐ │
│ • Transcript Metrics   │ • Structured Synthesis            │ │ Sandboxed Iframe        │ │
│   (Indexed Chunks)     │ • Source Badges (Brian Chesky...) │ │ (Custom CSS Component   │ │
│                        │ • [View Artifact] CTA             │ │  or Markdown Table)     │ │
│                        │                                   │ └─────────────────────────┘ │
│                        ├───────────────────────────────────┤                             │
│                        │ Message Composer & Skill Controls │                             │
└────────────────────────┴───────────────────────────────────┴─────────────────────────────┘
```

### 2.2 Responsive Adaptations
- **Desktop (`>= 1024px`):** Full 3-column workspace with side-by-side artifact viewer and persistent session drawer.
- **Tablet (`768px – 1023px`):** Collapsible session sidebar with slide-over drawer; split chat and artifact panel.
- **Mobile (`< 768px`):** Single-column stacked workflow with slide-in bottom sheets for artifact inspection and full-screen model selection modal.

---

## 3. Component Specifications

### 3.1 Model Selector (`src/components/ModelSelector/ModelSelector.tsx`)
- Displays available local and cloud inference options (`Ollama Local` vs. `Google Gemini`).
- Real-time status indicators (Green `Ready` badge vs. Grey `Offline` indicator with helpful configuration hints).
- Seamless switching without page reloads or loss of active chat history.

### 3.2 Chat Message Flow (`src/components/Chat/ChatMessage.tsx`)
- **Grounded Verification Banner:** Displays whether the response is fully grounded in indexed transcripts.
- **Source Citation Chips:** Clickable episode badges displaying guest name, episode title, and relevance score (`e.g., 94% match`).
- **One-Click Artifact Opening:** Automatically highlights when an artifact is attached to a message.

### 3.3 Artifact Viewer (`src/components/ArtifactViewer/ArtifactViewer.tsx`)
- **Dual Mode:** Tabbed switcher between interactive `Visual Preview` and `Raw Code/Markdown Source`.
- **Action Bar:**
  - `Copy`: One-click copy of sanitized markup or Markdown essay to system clipboard.
  - `Download`: Export artifact as `.html` or `.md` file.
  - `Close / Collapse`: Docks or expands the artifact panel smoothly.
- **Security Sandboxing:** All HTML rendered through `buildSecureIframeDoc()` with strict CSP headers and empty sandbox permissions.
