# SmartSupport AI - Intelligent Customer Support Management System

A full-stack customer support platform for **ShopEase**, a *fictional* online store (all orders,
policies and customers are sample data). Customers chat with an AI assistant, look up orders and
raise tickets; the support team manages tickets, conversations and the knowledge base the AI uses.

**Stack:** React + Vite · FastAPI · SQLAlchemy (SQLite / PostgreSQL) · Google Gemini (`google-genai`) ·
FAISS RAG · pytest. **Deploy:** Vercel (frontend) + Render (backend).

---

## What the app does

| Area | Features |
|---|---|
| **Customer chat** | Gemini assistant with conversation memory, typing indicator, suggested questions, **clear chat**, chat restored after refresh, retry on failure, order/refund/ticket cards, "sources" chips showing which knowledge-base entries were used |
| **RAG** | Policy documents + admin-managed FAQs -> Gemini embeddings -> FAISS. Strict grounding: if nothing matches, the assistant says it does not know and offers a ticket instead of guessing |
| **AI agent** | Gemini *manual* function calling: order status, refund status, product info, stock check, create ticket. Sentiment analysis + automatic escalation of angry customers |
| **Track order** | Order lookup page with progress stepper, shipping info and refund details (clearly labelled sample data) |
| **Tickets (customer)** | Create a ticket from a form, track it by ticket ID + email (or the chat session), see customer-visible updates |
| **Tickets (staff)** | Search, filter by status/priority, create, edit status & priority, internal/customer-visible notes, full history timeline, AI conversation summary, CSV export |
| **Dashboard (staff)** | Total / open / in-progress / pending / resolved tickets, conversations (total + active), priority/status/sentiment distributions, recent tickets, recent activity, average AI response time. All numbers come from the database; auto-refreshes every 20 s |
| **Conversations** | Customers: their own conversations, with *Continue conversation*. Staff: all conversations with sentiment |
| **Knowledge base (admin)** | View policy documents, add / edit / delete FAQs, see index status, rebuild the search index. Changes are re-indexed so the AI really uses them |
| **Security** | Staff login with two roles (agent, admin), salted PBKDF2 password hashes, signed expiring tokens, role checks on every staff endpoint, rate limiting, input validation, no API key in the browser |

## Roles

| Role | Can do |
|---|---|
| Customer (no login) | Chat, track orders, create/track tickets, see their own conversations |
| `agent` | Everything above + dashboard, ticket queue, all conversations |
| `admin` | Everything an agent can + knowledge-base management |

---

## What was fixed (from the project audit)

| Problem found | Fix |
|---|---|
| Random ticket IDs could collide -> 500 error | Sequential IDs `TKT-10001...` from the database id; duplicate open ticket per chat session prevented |
| All data endpoints were public | Login + roles; customers only see their own sessions |
| Server crashed at startup if Gemini failed while embedding | Index is built in a background thread; failures are logged, `/health` shows the state, admin can retry |
| Tool errors crashed the whole chat | Tools run in a safe wrapper; arguments filtered; failure reported to the model honestly |
| Slow answers: 3-7 sequential Gemini calls, no timeouts, "thinking" enabled | Sentiment + retrieval run in parallel, query/sentiment caching, 30 s timeout, thinking disabled for 2.5-flash (configurable) |
| 429/503 errors became vague 502s showing raw exception text | Retry with backoff on 429/503/timeouts; clean HTTP 429/503/504 with safe messages; raw errors only in server logs |
| AI could answer policy questions from general knowledge | System prompt forbids it; "no match" and "knowledge base unavailable" cases are handled explicitly |
| Retrieval used only the last message | Short follow-ups are combined with the previous question |
| Knowledge-base edits were ignored (index never refreshed) | FAQ CRUD in the database, fingerprint-based staleness, rebuild on every change |
| Wrong timestamps (UTC shown as local) | All times stored/sent as UTC with `Z`; browser converts correctly |
| Message order could break within the same second | Ordered by autoincrement id |
| SQLite on Render's ephemeral disk loses data | `DATABASE_URL` support for PostgreSQL |
| CORS: one origin only; frontend silently fell back to `localhost` | `ALLOWED_ORIGINS` list + optional regex; frontend reports a missing `VITE_API_URL` clearly; `vercel.json` SPA rewrite |
| No tests | 57 automated backend tests (Gemini and embeddings mocked) |

---

## Project structure

```
smartsupport-ai/
├── render.yaml                    optional Render blueprint
├── backend/
│   ├── main.py                    app, CORS, logging, health, error handlers
│   ├── config.py  database.py  models.py  schemas.py
│   ├── auth.py  ratelimit.py      staff auth (roles), rate limiting
│   ├── gemini_client.py           ONE place for Gemini: timeouts, retries, error mapping
│   ├── agent.py  tools.py         AI agent + manual function calling
│   ├── rag.py  vector_store.py  embeddings.py   RAG pipeline (FAISS)
│   ├── sentiment.py  memory.py  ticket_service.py  seed.py  mock_data.py
│   ├── routers/                   auth_router, chat, conversations, tickets, dashboard, kb, orders
│   ├── knowledge_base/*.txt       fictional policy documents (+ faq.txt = FAQ seed)
│   ├── tests/                     pytest suite
│   ├── requirements.txt  requirements-dev.txt  pytest.ini  .env.example  .python-version
└── frontend/
    ├── vercel.json  .env.example  package.json  vite.config.js
    └── src/
        ├── pages/        Chat, Orders, Support, History, Dashboard, Tickets, KnowledgeBase, Login
        ├── components/   Sidebar, Header, ChatWindow, cards, TicketTable, TicketDetails, TicketForm, Modal...
        ├── services/     api.js (all HTTP), auth.js, sessions.js
        ├── context/      AuthContext.jsx        hooks/  useSessionId, useHealth
        └── styles/       global, sidebar, chat, components, dashboard, forms
```

## How the AI answers (architecture)

```
Customer message
   │  (parallel)  ├─ sentiment (Gemini, cached)
   │              └─ RAG: embed question (cached) -> FAISS -> passages above RAG_MIN_SCORE
   ▼
Gemini  ◄── system prompt (rules + knowledge base + sentiment) + last 12 messages + tool declarations
   │ wants a tool? ──► your Python runs it ──► result back to Gemini   (max 4 rounds)
   ▼
Safety net: angry / repeatedly frustrated customer -> ticket (once per open ticket)
   ▼
Reply + cards + sources saved -> returned to React
```

---

## Local setup (Windows PowerShell)

Requires **Python 3.12** and **Node.js 18+**.

```powershell
# Backend
cd backend
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env            # then put your Gemini key in .env
.\venv\Scripts\python.exe -m uvicorn main:app --reload

# Frontend (second terminal)
cd frontend
npm install
npm run dev                       # http://localhost:5173
```

macOS/Linux: use `python3`, `source venv/bin/activate`, `cp`.
API docs: http://localhost:8000/docs · Health: http://localhost:8000/health

Demo staff accounts (local only): `admin / admin123`, `agent / agent123`.

## Running the tests

```powershell
cd backend
.\venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\venv\Scripts\python.exe -m pytest -q
```

Tests use a temporary database and mock Gemini + embeddings, so they need **no API key and no internet**.
They cover auth/roles, tickets (create, validate, search, filter, update, history, notes, CSV), dashboard numbers,
conversations, orders, the chat flow with tool calling, Gemini errors (429/503/bad key/timeouts), the knowledge base CRUD,
and RAG (chunking, FAISS search, updated FAQs being used after a rebuild).
Frontend checks are manual: see `TESTING.md`.

---

## Deployment

### 1. Backend on Render

1. Create a **PostgreSQL** database (Render, Neon or Supabase free tier) and copy its connection URL.
   *Why:* a free Render web service has an ephemeral disk - SQLite data would be wiped on every restart/deploy.
2. Render -> your web service (or **New -> Blueprint** using `render.yaml`).
   Root directory `backend`, build `pip install -r requirements.txt`,
   start `uvicorn main:app --host 0.0.0.0 --port $PORT`, health check path `/health`.
3. Environment variables:

   | Variable | Value |
   |---|---|
   | `PYTHON_VERSION` | `3.12.8` |
   | `APP_ENV` | `production` |
   | `GEMINI_API_KEY` | your key |
   | `DATABASE_URL` | the PostgreSQL URL |
   | `ALLOWED_ORIGINS` | your Vercel URL, e.g. `https://smartsupport-ai.vercel.app` (no trailing slash) |
   | `ADMIN_PASSWORD`, `AGENT_PASSWORD` | strong passwords (**required** - production has no defaults) |
   | `AUTH_SECRET` | long random string |

4. After the deploy, open `https://<your-service>.onrender.com/health` - expect `"status":"ok"`, `"gemini_configured":true`,
   and `knowledge_base.ready: true` after a few seconds.

### 2. Frontend on Vercel

1. Import the repo, set **Root Directory** to `frontend` (framework preset: Vite).
2. Add `VITE_API_URL=https://<your-service>.onrender.com` under **Environment Variables**
   **before** deploying (Vite bakes it in at build time; change it -> redeploy).
3. Deploy. `vercel.json` makes direct links like `/dashboard` work after refresh.

### 3. Smoke test the live site (do this yourself - nothing here was deployed by the author)

- `/health` is green; the sidebar status dot is green.
- Chat: "What is your refund policy?" answers with a *Sources* chip; "Where is ORD1001?" shows an order card.
- Ask something not in the knowledge base ("Do you sell cars?") - Ava must say she does not have that information.
- Staff login -> Dashboard shows numbers; create a ticket, change its status, refresh: it persists.
- Admin -> Knowledge Base: add an FAQ, ask the chatbot about it, it must use the new answer.
- Render free tier sleeps after inactivity: the first request can take 30-60 s (the UI shows a timeout message and you can retry).

---

## API overview

Public: `GET /health` · `POST /chat` · `GET /chat/history/{session_id}` · `GET /orders/samples` · `GET /orders/{id}` ·
`POST /tickets/public` · `POST /tickets/track` · `GET /conversations/mine?ids=` · `POST /auth/login`

Staff (agent/admin): `GET /tickets` (`status`, `priority`, `q`, `limit`) · `POST /tickets` · `GET/PATCH /tickets/{id}` ·
`POST /tickets/{id}/notes` · `GET /tickets/export/csv` · `GET /conversations` · `GET /conversations/{id}` ·
`GET /dashboard/overview` · `GET /dashboard/stats` · `GET /auth/me`

Admin: `GET /kb` · `GET /kb/status` · `POST /kb/faqs` · `PUT/DELETE /kb/faqs/{id}` · `POST /kb/rebuild`

Errors: 400/422 invalid input · 401 not logged in · 403 wrong role · 404 not found · 409 duplicate FAQ ·
429 rate limit / Gemini quota · 503/504 Gemini unavailable or slow · 500 misconfiguration.

## Honest limitations

- ShopEase data is fictional sample data; there is no real order system or payment.
- Customers are anonymous and identified only by a random session id; ticket tracking needs the ticket's email (or the chat session).
- Staff authentication is intentionally simple (two env-configured accounts, HMAC tokens, in-memory rate limits).
  A production system would add user management, password reset, refresh tokens and Redis-based rate limiting.
- `RAG_MIN_SCORE=0.55` is a sensible starting point; tune it with your own questions.
- Policy `.txt` files are edited in the repository (the admin UI manages FAQs and shows policies read-only).
- Streaming replies are not implemented; an answer appears when it is complete.
