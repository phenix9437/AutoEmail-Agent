# 🤖 Autonomous Email Agent

A production-ready, full-stack autonomous email management system powered by AI. Built with **FastAPI** (Python) backend and **Next.js** (React/TypeScript) frontend.

![Email Agent](https://img.shields.io/badge/AI-Powered-blue?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3.11+-green?style=for-the-badge&logo=python)
![Next.js](https://img.shields.io/badge/Next.js-14-black?style=for-the-badge&logo=next.js)
![FastAPI](https://img.shields.io/badge/FastAPI-0.109-009688?style=for-the-badge&logo=fastapi)

## ✨ Features

### 🧠 AI-Powered Intelligence
- **Smart Classification**: Automatically categorizes emails into 8 categories (spam, urgent, meeting, task, ticket, informational, personal, promotional)
- **NER Extraction**: Extracts people, organizations, dates, times, locations, money, and contact information
- **Intent Analysis**: Understands email intent (request meeting, ask for info, task assignment, etc.)
- **Sentiment Analysis**: Detects positive, negative, or neutral sentiment

### 🤖 Agentic Decision Layer
- **Intelligent Routing**: Decides whether to auto-reply, create drafts, schedule meetings, or take other actions
- **Confidence Scoring**: Multi-factor confidence calculation for decision reliability
- **Risk Assessment**: Evaluates risk level before executing actions
- **Rollback Support**: Full audit trail with ability to undo actions

### ✍️ Writing Style Learning
- **Style Embedding**: Learns from user's sent emails to capture writing style
- **Personalized Replies**: Generates replies that match your tone, vocabulary, and patterns
- **Style Metrics**: Tracks formality, sentence length, common phrases, greetings/closings

### ⚡ Automation Engine
- **Custom Rules**: Create conditions and actions for automatic email processing
- **Background Jobs**: Cron-based inbox polling and automation execution
- **Rate Limiting**: Prevent rule over-execution with daily limits

### 📊 Dashboard & UI
- **Modern Interface**: Beautiful, responsive UI with dark theme
- **Real-time Stats**: Inbox statistics, category distribution, action timeline
- **Email Categories**: Filter and organize emails by AI classification
- **Reply Composer**: AI-suggested replies with edit, regenerate, and tone selection

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Frontend (Next.js 14)                     │
│  Dashboard │ Inbox │ Email View │ Actions │ Rules │ Settings │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    Backend (FastAPI)                         │
│  ┌─────────┐ ┌──────────┐ ┌─────────┐ ┌─────────────────┐  │
│  │ Auth    │ │ Gmail    │ │ ML      │ │ Agent           │  │
│  │ Service │ │ Service  │ │ Pipeline│ │ Decision Engine │  │
│  └─────────┘ └──────────┘ └─────────┘ └─────────────────┘  │
│  ┌─────────┐ ┌──────────┐ ┌─────────┐ ┌─────────────────┐  │
│  │Calendar │ │ Style    │ │ Rules   │ │ Action          │  │
│  │ Service │ │ Learning │ │ Engine  │ │ Executor        │  │
│  └─────────┘ └──────────┘ └─────────┘ └─────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                              │
         ┌────────────────────┼────────────────────┐
         ▼                    ▼                    ▼
   ┌──────────┐        ┌──────────┐        ┌──────────────┐
   │PostgreSQL│        │  Redis   │        │ Google APIs  │
   │ Database │        │  Cache   │        │ Gmail/Calendar│
   └──────────┘        └──────────┘        └──────────────┘
```

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- Docker & Docker Compose (optional)
- Google Cloud Project with Gmail & Calendar APIs enabled
- OpenAI API key

### 1. Clone & Setup

```bash
# Clone the repository
git clone <repository-url>
cd "Email AI"

# Backend setup
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Frontend setup
cd ../frontend
npm install
```

### 2. Configure Environment

Create `.env` files:

**Backend (`backend/.env`):**
```env
DATABASE_URL=sqlite+aiosqlite:///./email_agent.db
REDIS_URL=redis://localhost:6379/0

GOOGLE_CLIENT_ID=your-google-client-id
GOOGLE_CLIENT_SECRET=your-google-client-secret
GOOGLE_REDIRECT_URI=http://localhost:8000/api/v1/auth/callback

SECRET_KEY=your-super-secret-key
OPENAI_API_KEY=sk-your-openai-api-key

CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
FRONTEND_URL=http://localhost:3000
```

**Frontend (`frontend/.env.local`):**
```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

### 3. Run with Docker Compose

```bash
docker-compose up -d
```

Or run services individually:

```bash
# Backend
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Celery Worker (separate terminal)
celery -A app.workers.celery_app worker --loglevel=info

# Celery Beat (separate terminal)
celery -A app.workers.celery_app beat --loglevel=info

# Frontend
cd frontend
npm run dev
```

### 4. Access the Application

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **Flower (Celery Monitor)**: http://localhost:5555

## 📚 API Reference

### Authentication
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/auth/login` | GET | Get Google OAuth URL |
| `/api/v1/auth/callback` | GET | OAuth callback handler |
| `/api/v1/auth/logout` | POST | Logout user |

### Inbox & Emails
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/inbox/stats` | GET | Get inbox statistics |
| `/api/v1/inbox/sync` | POST | Sync emails from Gmail |
| `/api/v1/emails` | GET | List emails with filters |
| `/api/v1/emails/{id}` | GET | Get email detail |
| `/api/v1/emails/send` | POST | Send email |

### Classifications
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/classifications/{id}` | GET | Get email classification |
| `/api/v1/classifications/{id}/classify` | POST | Classify email |
| `/api/v1/classifications/batch` | POST | Batch classify |

### Agent Actions
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/actions` | GET | List actions |
| `/api/v1/actions/pending` | GET | Get pending actions |
| `/api/v1/actions/{id}/approve` | POST | Approve/reject action |
| `/api/v1/actions/{id}/rollback` | POST | Rollback action |
| `/api/v1/actions/process/{email_id}` | POST | Process email with agent |

### Replies
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/replies/{email_id}` | GET | Get suggested reply |
| `/api/v1/replies/{email_id}/regenerate` | POST | Regenerate reply |
| `/api/v1/replies/{email_id}/approve` | POST | Send or save draft |

### Automation Rules
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/rules` | GET/POST | List/create rules |
| `/api/v1/rules/{id}` | GET/PUT/DELETE | CRUD operations |
| `/api/v1/rules/{id}/toggle` | POST | Enable/disable rule |

## 🛠️ Technology Stack

### Backend
- **FastAPI** - Modern async Python web framework
- **SQLAlchemy 2.0** - Async ORM with PostgreSQL/SQLite
- **Celery + Redis** - Background task processing
- **OpenAI GPT-4** - LLM for classification and generation
- **spaCy** - NER and NLP processing
- **Google APIs** - Gmail and Calendar integration

### Frontend
- **Next.js 14** - React framework with App Router
- **TanStack Query** - Data fetching and caching
- **Zustand** - State management
- **Tailwind CSS** - Styling
- **Framer Motion** - Animations
- **Radix UI** - Accessible components

## 📁 Project Structure

```
Email AI/
├── backend/
│   ├── app/
│   │   ├── api/endpoints/      # REST API endpoints
│   │   ├── agents/             # Agentic decision layer
│   │   ├── ml/                 # ML/NLP pipeline
│   │   ├── models/             # SQLAlchemy models
│   │   ├── schemas/            # Pydantic schemas
│   │   ├── services/           # Business logic
│   │   ├── workers/            # Celery tasks
│   │   └── utils/              # Utilities
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── app/                # Next.js pages
│   │   ├── components/         # React components
│   │   ├── lib/                # API client & utils
│   │   ├── stores/             # Zustand stores
│   │   └── types/              # TypeScript types
│   ├── package.json
│   └── Dockerfile
├── docker-compose.yml
└── README.md
```

## 🔒 Security

- **OAuth 2.0** - Secure Google authentication
- **JWT Tokens** - Stateless session management
- **Encrypted Storage** - OAuth tokens encrypted at rest
- **CORS Protection** - Strict origin whitelist
- **Audit Logging** - All agent actions logged

## 📊 ML Pipeline

1. **Classification** - GPT-4o-mini with fallback to rule-based
2. **NER** - spaCy + regex for entity extraction
3. **Intent** - GPT-4o-mini for intent and action extraction
4. **Embeddings** - text-embedding-3-small for style learning
5. **Reply Generation** - GPT-4o with style conditioning

## 🤝 Contributing

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License.

---

Built with ❤️ for intelligent email management.

