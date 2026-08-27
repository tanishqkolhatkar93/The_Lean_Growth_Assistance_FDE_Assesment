import { Session, Message, Source, Artifact, ModelOption, PromptExample } from '../types';

export const MOCK_MODEL_OPTIONS: ModelOption[] = [
  {
    provider: 'ollama',
    model_name: 'llama3.2:3b',
    display_name: 'Ollama (Llama 3.2)',
    type: 'local',
    status: 'available',
    badge: 'Local Demo',
    description: 'Mandatory local inference via Ollama runtime at localhost:11434',
    status_message: 'Ollama is running locally',
  },
  {
    provider: 'gemini',
    model_name: 'gemini-2.5-flash',
    display_name: 'Gemini 2.5 Flash',
    type: 'cloud',
    status: 'available',
    badge: 'Cloud Provider',
    description: 'Google GenAI Cloud inference with server-side API key protection',
    status_message: 'Cloud API connected',
  },
];

export const MOCK_PROMPT_EXAMPLES: PromptExample[] = [
  {
    id: 'ex-1',
    category: 'Retention',
    title: 'Diagnose startup retention vs acquisition',
    prompt: 'How should an early-stage B2B or consumer startup evaluate whether their retention curve is flattening before scaling paid acquisition?',
    skillHint: 'qa',
  },
  {
    id: 'ex-2',
    category: 'Growth Teams',
    title: 'Structure a high-velocity growth team',
    prompt: 'What are the most common pitfalls when companies spin up their first dedicated growth team, and how did Brian Balfour and Fareed Mosavat recommend structuring it?',
    skillHint: 'qa',
  },
  {
    id: 'ex-3',
    category: 'Ship 30 Essay',
    title: 'Generate Ship 30 essay on Product-Led Growth',
    prompt: 'Write a Ship 30 for 30–style essay synthesizing Elena Verna and Casey Winters’ core lessons on Product-Led Sales and self-serve onboarding.',
    skillHint: 'ship30',
  },
  {
    id: 'ex-4',
    category: 'Prioritization',
    title: 'LNO Framework & radical focus',
    prompt: 'How does Shreyas Doshi explain the LNO Framework (Leverage, Neutral, Overhead) for PM prioritization, and how should leaders apply it to quarterly planning?',
    skillHint: 'qa',
  },
];

// Sample Artifacts
export const MOCK_SHIP30_ESSAY_ARTIFACT: Artifact = {
  id: 'art-ship30-01',
  session_id: 'session-2',
  message_id: 'msg-s2-a2',
  type: 'markdown',
  title: 'The Growth Loop Playbook: Why Funnels Leak and Loops Compound',
  is_sanitized: true,
  word_count: 1240,
  created_at: '2026-08-26T14:32:00Z',
  security_policy_notes: 'Markdown parsed with strict syntax tree validation and sanitized HTML boundaries.',
  content: `# The Growth Loop Playbook: Why Funnels Leak and Loops Compound

Most product leaders are obsessed with building wider acquisition funnels.

They pour ad spend into the top, celebrate spikes in raw signups, and wonder why revenue plateaus six months later.

Here is the hard truth from hundreds of high-growth tech executives: **Funnels only spend energy. Growth loops reinvest it.**

If you want sustainable, defensible scale, you must stop treating growth as a linear conveyor belt and start engineering closed loops.

---

### The Fatal Flaw of Linear Funnels

Traditional marketing funnels treat customer acquisition as a one-directional descent:
1. **Acquire:** Drive traffic to a landing page.
2. **Convert:** Push users through onboarding.
3. **Retain:** Send automated reminder emails.

The problem? **Every new user requires net-new capital or manual labor.** 

When your acquisition spend stops, your growth engine stalls instantly. As Casey Winters (former Chief Product Officer at Eventbrite and growth lead at Pinterest/Grubhub) points out: *“A funnel represents a series of steps where you lose people at every stage. A loop takes the output of one cohort of users and automatically feeds it back as the acquisition or retention input for the next cohort.”*

---

### Anatomy of a Self-Sustaining Growth Loop

Every compounding loop operates on a 4-step cyclical engine:

\`\`\`
[1. User Action] ──> [2. Generated Value] ──> [3. Distribution Channel] ──> [4. New User Acquisition]
       ▲                                                                            │
       └────────────────────────────────────────────────────────────────────────────┘
\`\`\`

To engineer your own loop, identify where user activity naturally creates collateral value:

1. **Supply-Driven Content Loops (Pinterest, Yelp, G2):** 
   A user creates or organizes content. Search engines index that content. Organic Google searchers discover it, sign up, and create more content.
2. **Viral / Collaborative Loops (Figma, Loom, Slack):** 
   A user completes their job-to-be-done only by inviting teammates or sharing an artifact externally. The recipient experiences value and signs up to respond.
3. **Paid Reinvestment Loops (Booking.com, Supercell):** 
   High lifetime value (LTV) and fast payback windows allow you to immediately reinvest cash flows into bidding for the next user cohort.

---

### Why Retention Is the Ceiling of Your Growth

Before you touch acquisition loops, you must verify your **retention curve**.

Elena Verna (Growth Advisor at Dropbox, Amplitude, Miro) emphasizes that scaling acquisition on an un-retained product is the fastest way to burn runway:

> *"Growth is not acquisition. Growth is retention multiplied by monetization. If your cohort retention curve never flattens parallel to the x-axis, you have zero product-market fit. No growth hack will save you."*

#### The 3-Step Retention Audit:
- **Plot Cohort Activity:** Track 30-day, 60-day, and 90-day active cohorts.
- **Find the Terminal Value:** Does the curve stabilize at 15–20%? If it drops to zero, stop all paid channels.
- **Identify the Aha! Milestone:** Determine the single behavioral trigger correlated with 90-day retention (e.g., Slack's 2,000 sent messages, Dropbox's 1 file in 1 folder on 1 device).

---

### Structuring Teams Around Loops Instead of Silos

Most legacy organizations divide teams by marketing channels: *SEO Team, Paid Ads Team, Lifecycle Team*.

High-velocity product teams (like those structured by Brian Balfour and Fareed Mosavat) build **Cross-Functional Squads dedicated to a single loop**:

| Squad Model | Focus Metric | Typical Team Composition |
| :--- | :--- | :--- |
| **Self-Serve Activation** | Time-to-Value (TTV) | 1 PM, 2 Fullstack Eng, 1 Designer, 1 Data Scientist |
| **Viral Referral Loop** | Invites sent per active user (K-factor) | 1 PM, 2 Eng, 1 Product Designer, 1 Growth Analyst |
| **Content SEO Flywheel** | Indexed pages generating >1 sign-up/mo | 1 PM, 1 Eng, 1 SEO Content Strategist, 1 Analytics Eng |

---

### The 4-Week Implementation Checklist

To transition your product organization from funnel thinking to loop engineering, execute this roadmap:

1. **Week 1 (Map Current Inefficiencies):** Audit where 80% of current signups originate. Are they linear or loop-driven?
2. **Week 2 (Isolate Natural Byproducts):** What do users create during regular usage that external people care about (reports, links, videos, public data)?
3. **Week 3 (Reduce Friction to Share):** Make the artifact publicly accessible with zero login barriers for consumers.
4. **Week 4 (Instrument Cohort Retention):** Ship automated Mixpanel/Amplitude tracking on the primary loop's return-rate velocity.

### Final Takeaway

Growth is not magic; it is **physics**. Funnels dissipate energy. Loops conserve and amplify it. 

Find the single organic loop native to your product's core utility, guard its retention baseline relentlessly, and let compound interest do the heavy lifting.`,
};

export const MOCK_HTML_ARTIFACT: Artifact = {
  id: 'art-html-02',
  session_id: 'session-1',
  message_id: 'msg-s1-a2',
  type: 'html',
  title: 'Interactive Retention Cohort & Unit Economics Calculator',
  is_sanitized: true,
  word_count: 380,
  created_at: '2026-08-26T11:15:00Z',
  security_policy_notes: 'Rendered in isolated iframe with sandbox="allow-popups", script execution restricted.',
  content: `<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <style>
    :root {
      --bg: #090d16;
      --card-bg: #111827;
      --border: #1f2937;
      --text: #f3f4f6;
      --text-dim: #9ca3af;
      --amber: #f59e0b;
      --green: #10b981;
      --blue: #3b82f6;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      padding: 24px;
      line-height: 1.5;
    }
    .header {
      margin-bottom: 24px;
      border-bottom: 1px solid var(--border);
      padding-bottom: 16px;
    }
    h1 { font-size: 20px; font-weight: 700; color: #ffffff; margin-bottom: 4px; }
    p.subtitle { font-size: 13px; color: var(--text-dim); }
    .grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
      gap: 16px;
      margin-bottom: 24px;
    }
    .card {
      background: var(--card-bg);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 16px;
    }
    .card-title { font-size: 12px; text-transform: uppercase; letter-spacing: 0.05em; color: var(--text-dim); margin-bottom: 8px; }
    .card-metric { font-size: 24px; font-weight: 700; color: var(--amber); }
    .card-desc { font-size: 12px; color: var(--text-dim); margin-top: 4px; }
    table {
      width: 100%;
      border-collapse: collapse;
      background: var(--card-bg);
      border: 1px solid var(--border);
      border-radius: 8px;
      overflow: hidden;
      font-size: 13px;
    }
    th, td {
      padding: 12px 16px;
      text-align: left;
      border-bottom: 1px solid var(--border);
    }
    th {
      background: #1e293b;
      color: #e2e8f0;
      font-weight: 600;
      font-size: 12px;
    }
    tr:last-child td { border-bottom: none; }
    .status-badge {
      display: inline-block;
      padding: 2px 8px;
      border-radius: 4px;
      font-size: 11px;
      font-weight: 600;
    }
    .healthy { background: rgba(16, 185, 129, 0.2); color: var(--green); }
    .warning { background: rgba(245, 158, 11, 0.2); color: var(--amber); }
  </style>
</head>
<body>
  <div class="header">
    <h1>Lenny's Growth Benchmark: Retention Matrix</h1>
    <p class="subtitle">Heuristic baseline standards derived from 50+ guest interviews (Casey Winters, Elena Verna, Brian Balfour).</p>
  </div>

  <div class="grid">
    <div class="card">
      <div class="card-title">Consumer Social Baseline</div>
      <div class="card-metric">25% — 30%</div>
      <div class="card-desc">Day 30 flattened retention required for scale.</div>
    </div>
    <div class="card">
      <div class="card-title">B2B SMB / Self-Serve</div>
      <div class="card-metric">50% — 60%</div>
      <div class="card-desc">Month 12 logo retention baseline.</div>
    </div>
    <div class="card">
      <div class="card-title">Enterprise SaaS</div>
      <div class="card-metric">110%+ NRR</div>
      <div class="card-desc">Net Revenue Retention via seat expansion.</div>
    </div>
  </div>

  <table>
    <thead>
      <tr>
        <th>Product Category</th>
        <th>Primary Growth Loop</th>
        <th>Aha! Target Window</th>
        <th>Benchmark Health</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Collaborative B2B</strong> (Figma, Miro)</td>
        <td>Multiplayer Invitation Loop</td>
        <td>Within 72 hours of signup</td>
        <td><span class="status-badge healthy">Healthy (≥60% M12)</span></td>
      </tr>
      <tr>
        <td><strong>UGC / Content SEO</strong> (Pinterest, G2)</td>
        <td>Organic Indexing Flywheel</td>
        <td>1st Session (Content consumed)</td>
        <td><span class="status-badge healthy">Compounding Loop</span></td>
      </tr>
      <tr>
        <td><strong>Paid D2C / Utility</strong></td>
        <td>Direct Payback Reinvestment</td>
        <td>Instant First Transaction</td>
        <td><span class="status-badge warning">High Churn Risk</span></td>
      </tr>
    </tbody>
  </table>
</body>
</html>`,
};

// Sources
export const MOCK_SOURCES_RETENTION: Source[] = [
  {
    id: 'src-casey-01',
    episode_id: 'ep-casey-winters',
    episode_title: 'Casey Winters on why funnels fail and how to design compounding growth loops',
    guest: 'Casey Winters',
    chunk_index: 4,
    chunk_id: 'chunk_ep_casey_004',
    relevance_score: 0.94,
    source_url: 'https://www.lennyspodcast.com/casey-winters-on-growth-loops',
    timestamp_hint: '18:42',
    content: 'A funnel represents a series of steps where you lose people at every stage. A loop takes the output of one cohort of users and automatically feeds it back as the acquisition or retention input for the next cohort. If you do not have a loop, your customer acquisition cost (CAC) will outgrow your monetization capacity.',
  },
  {
    id: 'src-elena-01',
    episode_id: 'ep-elena-verna',
    episode_title: 'Elena Verna on PLG, B2B growth loops, and why marketing needs product',
    guest: 'Elena Verna',
    chunk_index: 12,
    chunk_id: 'chunk_ep_elena_012',
    relevance_score: 0.91,
    source_url: 'https://www.lennyspodcast.com/elena-verna-product-led-growth',
    timestamp_hint: '34:10',
    content: 'Growth is not acquisition. Growth is retention multiplied by monetization. If your cohort retention curve never flattens parallel to the x-axis, you do not have product-market fit. Trying to optimize acquisition before retention is like pouring water into a leaky bucket with no bottom.',
  },
  {
    id: 'src-brian-01',
    episode_id: 'ep-brian-balfour',
    episode_title: 'Brian Balfour on the 4 Fits: Market-Product, Product-Channel, Channel-Model, Model-Market',
    guest: 'Brian Balfour',
    chunk_index: 8,
    chunk_id: 'chunk_ep_brian_008',
    relevance_score: 0.88,
    source_url: 'https://www.lennyspodcast.com/brian-balfour-four-fits',
    timestamp_hint: '42:15',
    content: 'You cannot think about product and channel in silos. Products are built to fit channels, not the other way around. Channels define the rules. When your retention engine matches your channel distribution model, you unlock organic compounding velocity.',
  },
];

export const MOCK_SOURCES_GROWTH_TEAMS: Source[] = [
  {
    id: 'src-fareed-01',
    episode_id: 'ep-fareed-mosavat',
    episode_title: 'Fareed Mosavat on how to build high-impact growth and product teams',
    guest: 'Fareed Mosavat',
    chunk_index: 6,
    chunk_id: 'chunk_ep_fareed_006',
    relevance_score: 0.93,
    source_url: 'https://www.lennyspodcast.com/fareed-mosavat-growth-teams',
    timestamp_hint: '22:05',
    content: 'The number one mistake when creating a growth team is assigning them a random list of low-conviction growth hacks. A real growth team is a product engineering squad that removes friction across the activation, monetization, and engagement loops.',
  },
  {
    id: 'src-brian-02',
    episode_id: 'ep-brian-balfour',
    episode_title: 'Brian Balfour on the 4 Fits and Growth Team Organization',
    guest: 'Brian Balfour',
    chunk_index: 15,
    chunk_id: 'chunk_ep_brian_015',
    relevance_score: 0.89,
    source_url: 'https://www.lennyspodcast.com/brian-balfour-four-fits',
    timestamp_hint: '51:30',
    content: 'Structure your growth pods around specific phases of the customer journey: Acquisition, Activation, Monetization, and Resurrection. Give each pod a single North Star metric and full autonomy over the engineering roadmap for that journey.',
  },
];

// Prepopulated Sessions
export const MOCK_SESSIONS: Session[] = [
  {
    id: 'session-1',
    title: 'Startup Retention Curves & Growth Loops',
    created_at: '2026-08-26T11:00:00Z',
    updated_at: '2026-08-26T11:15:00Z',
    message_count: 2,
    preview_text: 'How should an early-stage startup measure retention before scaling paid channels?',
  },
  {
    id: 'session-2',
    title: 'Ship 30 Essay: Funnels vs Compounding Loops',
    created_at: '2026-08-26T14:15:00Z',
    updated_at: '2026-08-26T14:32:00Z',
    message_count: 2,
    preview_text: 'Write a Ship 30 for 30 essay synthesizing Elena Verna and Casey Winters...',
  },
  {
    id: 'session-3',
    title: 'Structuring High-Velocity Growth Squads',
    created_at: '2026-08-25T09:20:00Z',
    updated_at: '2026-08-25T09:40:00Z',
    message_count: 2,
    preview_text: 'What are the common pitfalls when companies spin up their first growth team?',
  },
  {
    id: 'session-4',
    title: 'Insufficient Evidence Example (Out-of-domain)',
    created_at: '2026-08-24T16:10:00Z',
    updated_at: '2026-08-24T16:12:00Z',
    message_count: 2,
    preview_text: 'What is the tax implication of commercial real estate 1031 exchanges?',
  },
];

// Session Messages Map
export const MOCK_MESSAGES_BY_SESSION: Record<string, Message[]> = {
  'session-1': [
    {
      id: 'msg-s1-u1',
      session_id: 'session-1',
      role: 'user',
      content: 'How should an early-stage startup evaluate whether their retention curve is flattening before scaling paid acquisition?',
      created_at: '2026-08-26T11:02:00Z',
    },
    {
      id: 'msg-s1-a2',
      session_id: 'session-1',
      role: 'assistant',
      content: `Based on transcript evidence from **Casey Winters** and **Elena Verna**, early-stage startups must treat retention as the mathematical prerequisite to growth.

### 1. The Flattening Retention Curve Test
As **Elena Verna** notes, you cannot evaluate retention from top-level aggregate active user counts. You must plot **cohort retention curves** over time (Days 0 to 90 for consumer, Months 0 to 12 for B2B):
- **Unhealthy Curve:** The line continually trends down toward zero. This indicates churn is absolute, and any acquisition spend is essentially wasted.
- **Healthy Flattened Curve:** The line levels off parallel to the horizontal axis (e.g., stabilizing at 20% for consumer social or 50–60% for B2B SMB). The users who remain form your permanent core audience.

### 2. Funnels Leak; Loops Reinvest
**Casey Winters** highlights that traditional marketing funnels are linear energy sinks. Before spending capital on ads:
1. Identify your **Aha! milestone** (the specific product action correlated with long-term retention).
2. Measure your natural **reinvestment loop** (whether existing users create artifacts, invite coworkers, or generate organic SEO content).

I have also generated an interactive **Retention Cohort & Unit Economics Matrix** artifact for your workspace.`,
      created_at: '2026-08-26T11:04:30Z',
      grounded_state: 'sufficient',
      sources: MOCK_SOURCES_RETENTION,
      artifact: MOCK_HTML_ARTIFACT,
      llm_provider: 'ollama',
      llm_model: 'llama3.2:3b',
      latency_ms: 1420,
      skill_used: 'qa',
    },
  ],
  'session-2': [
    {
      id: 'msg-s2-u1',
      session_id: 'session-2',
      role: 'user',
      content: 'Write a Ship 30 for 30–style essay synthesizing Elena Verna and Casey Winters’ core lessons on Product-Led Sales and self-serve onboarding.',
      created_at: '2026-08-26T14:18:00Z',
    },
    {
      id: 'msg-s2-a2',
      session_id: 'session-2',
      role: 'assistant',
      content: `I have synthesized the transcript lessons from **Elena Verna** and **Casey Winters** into a complete **Ship 30 for 30–style essay** (~1,240 words).

### Key Encoded Principles Applied:
- **Hook & Contrast:** Juxtaposes leaky linear acquisition funnels against compounding self-serve growth loops.
- **Skimmable Hierarchy:** Utilizes bolded anchor phrases, short punchy paragraphs, and structured markdown tables.
- **Strict Grounding:** Every framework stems directly from transcript citations (Supply loops, Viral multiplayer loops, and 3-step retention audits).
- **Practical Roadmap:** Concludes with an actionable 4-week implementation schedule.

The full formatted document is now loaded in the **Artifact Viewer** to the right.`,
      created_at: '2026-08-26T14:21:00Z',
      grounded_state: 'sufficient',
      sources: MOCK_SOURCES_RETENTION,
      artifact: MOCK_SHIP30_ESSAY_ARTIFACT,
      llm_provider: 'gemini',
      llm_model: 'gemini-2.5-flash',
      latency_ms: 1890,
      skill_used: 'ship30',
    },
  ],
  'session-3': [
    {
      id: 'msg-s3-u1',
      session_id: 'session-3',
      role: 'user',
      content: 'What are the most common pitfalls when companies spin up their first dedicated growth team, and how did Brian Balfour and Fareed Mosavat recommend structuring it?',
      created_at: '2026-08-25T09:22:00Z',
    },
    {
      id: 'msg-s3-a2',
      session_id: 'session-3',
      role: 'assistant',
      content: `According to **Fareed Mosavat** (former VP of Growth at Reforge / Slack) and **Brian Balfour** (Founder & CEO of Reforge), there are three critical pitfalls when standing up a first growth team:

### 1. Treating Growth as "Marketing Hacks" Rather Than Product Engineering
**Fareed Mosavat** observes that leadership often hands a new growth team a disconnected backlog of button color tests and popup ideas. In reality, a growth team must be a fully staffed cross-functional product squad (PM, full-stack engineers, designer, data analyst) with direct authority over the onboarding and activation code paths.

### 2. Lack of a Single Journey Metric
**Brian Balfour** advises structuring squads around discrete stages of customer momentum:
- **Activation Squad:** Owns Time-to-Value (TTV) and Day 1–7 milestone completion.
- **Monetization Squad:** Owns paywall friction, pricing tier transitions, and expansion triggers.
- **Engagement / Loop Squad:** Owns invite mechanics and recurring habit loops.

### 3. Starving the Growth Team of Engineering Resources
A growth team that has to negotiate with core feature teams for engineer time will fail. Dedicated engineering capacity is non-negotiable.`,
      created_at: '2026-08-25T09:24:10Z',
      grounded_state: 'sufficient',
      sources: MOCK_SOURCES_GROWTH_TEAMS,
      llm_provider: 'ollama',
      llm_model: 'llama3.2:3b',
      latency_ms: 1610,
      skill_used: 'qa',
    },
  ],
  'session-4': [
    {
      id: 'msg-s4-u1',
      session_id: 'session-4',
      role: 'user',
      content: 'What is the tax implication of commercial real estate 1031 exchanges in California?',
      created_at: '2026-08-24T16:10:30Z',
    },
    {
      id: 'msg-s4-a2',
      session_id: 'session-4',
      role: 'assistant',
      content: `I could not find sufficient relevant evidence in the available Lenny's Podcast transcript corpus to answer this question.

The knowledge base is strictly focused on **product management, software growth loops, startup strategy, team organization, and leadership** discussed on Lenny's Podcast. It does not cover commercial real estate taxation or general legal advice.

Please try asking a product or growth-related question (e.g., pricing strategy, PLG vs sales-led, retention metrics, or PM hiring).`,
      created_at: '2026-08-24T16:11:15Z',
      grounded_state: 'insufficient',
      sources: [],
      llm_provider: 'ollama',
      llm_model: 'llama3.2:3b',
      latency_ms: 620,
      skill_used: 'qa',
    },
  ],
};
