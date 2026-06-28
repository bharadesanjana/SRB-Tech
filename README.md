# SRB Tech — Smart Retail Business Technology

A production-ready full-stack AI SaaS platform for retail business management.

## 🏗️ Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React + Vite + Tailwind CSS |
| Backend | FastAPI (Python) |
| Database | MongoDB |
| Authentication | JWT (JSON Web Tokens) |
| Routing | React Router v6 |
| State | React Context API |

## 📁 Project Structure

```
SRB-Tech/
├── frontend/               # React + Vite App
│   └── src/
│       ├── assets/
│       ├── components/     # Sidebar, Navbar, ProductModal
│       ├── pages/          # Login, Dashboard, Products, AgentChat
│       ├── layouts/        # MainLayout
│       ├── routes/         # ProtectedRoute
│       ├── services/       # authService, productService, agentService
│       ├── context/        # AuthContext
│       └── hooks/          # useAuth, useProducts
│
└── backend/                # FastAPI App
    ├── main.py
    ├── config/             # database, settings
    ├── models/             # product, user (Pydantic)
    ├── routes/             # auth, products, agent
    ├── services/           # auth_service, product_service
    ├── agents/             # retail_agent (AI logic)
    └── utils/              # jwt_handler
```

## 🚀 Getting Started

### Prerequisites
- Node.js 18+
- Python 3.10+
- MongoDB (local or Atlas)

### Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at: http://localhost:5173

### Backend Setup

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload
```

Backend runs at: http://localhost:8000

API Docs: http://localhost:8000/docs

### Seed Sample Data (optional)

```bash
cd backend
python seed_data.py
```

## 🔐 Demo Credentials

| Field | Value |
|---|---|
| Email | admin@srbtech.com |
| Password | admin123 |

> These demo credentials work even without a MongoDB connection (built-in fallback).

## 📋 API Endpoints

| Method | Path | Description | Auth |
|---|---|---|---|
| GET | / | Health check | No |
| POST | /api/auth/register | Register user | No |
| POST | /api/auth/login | Login + get token | No |
| GET | /api/auth/me | Get current user | Yes |
| GET | /api/products | List all products | Yes |
| POST | /api/products | Create product | Yes |
| PUT | /api/products/{id} | Update product | Yes |
| DELETE | /api/products/{id} | Delete product | Yes |
| GET | /api/products/stats | Product statistics | Yes |
| POST | /api/agent/chat | AI chat | Yes |

## 🎨 Pages

- **`/`** — Login page
- **`/dashboard`** — KPI cards, activity feed, system status
- **`/products`** — Inventory table with CRUD operations
- **`/agent-chat`** — AI-powered retail assistant chat

## ⚙️ Environment Variables

### Frontend (`.env`)
```
VITE_API_URL=http://localhost:8000
```

### Backend (`.env`)
```
MONGODB_URL=mongodb://localhost:27017
DATABASE_NAME=srbtech
SECRET_KEY=your-secret-key
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440
CORS_ORIGINS=["http://localhost:5173"]
```
