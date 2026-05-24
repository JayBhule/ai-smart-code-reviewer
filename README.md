# 🤖 AI-Powered Smart Code Review System

<div align="center">

![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111-green?logo=fastapi)
![Streamlit](https://img.shields.io/badge/Streamlit-1.35-red?logo=streamlit)
![MongoDB](https://img.shields.io/badge/MongoDB-Motor-green?logo=mongodb)
![Groq](https://img.shields.io/badge/LLM-Groq%20API-orange)

**An AI-powered platform that reviews your code, detects bugs, suggests improvements, and scores code quality — powered by Groq LLM.**

</div>

---

## 🌟 Features

| Feature | Description |
|---|---|
| **📁 File Upload** | Upload `.py`, `.js`, `.java`, `.cpp` files (max 1 MB) |
| **📝 Paste Code** | Direct code input with language selection |
| **🤖 AI Review** | Powered by Groq's `llama3-70b-8192` model |
| **🐛 Bug Detection** | Finds syntax issues, undefined variables, logic errors |
| **🔒 Security Scan** | Detects SQL injection, XSS, hardcoded secrets + CWE refs |
| **💡 Improvements** | Optimization, best practices, cleaner code suggestions |
| **📊 Quality Scores** | Readability, Performance, Security, Maintainability (0–10) |
| **📈 Radar Chart** | Visual Plotly chart of code quality dimensions |
| **📚 Review History** | All past reviews stored in MongoDB, paginated |
| **🐙 GitHub Analyzer** | Paste a GitHub repo URL → analyze all source files |
| **📥 PDF Export** | Download formatted PDF report with ReportLab |
| **🔐 Auth** | JWT-based login/signup with bcrypt password hashing |
| **⚡ Result Caching** | Same code + language always returns identical scores (SHA-256 hash cache) |
| **💬 Smart Auth Errors** | Clear messages for wrong password, invalid email, rate-limit, duplicate account |

---

## 🏗️ Architecture

```
ai_smart_code_reviewer/
├── backend/               # FastAPI backend
│   ├── main.py            # App entry point, CORS, security headers
│   ├── config.py          # Settings (pydantic-settings)
│   ├── database.py        # MongoDB Motor async connection
│   ├── routes/            # API route handlers
│   │   ├── auth.py        # POST /auth/register, /auth/login
│   │   ├── review.py      # POST /review/analyze, GET /review/history
│   │   ├── github_analyzer.py  # POST /github/analyze
│   │   └── export.py      # GET /export/pdf/{review_id}
│   ├── services/          # Business logic
│   │   ├── ai_service.py  # Groq API integration
│   │   ├── auth_service.py
│   │   ├── review_service.py
│   │   └── github_service.py
│   ├── models/            # Pydantic data models
│   │   ├── user.py
│   │   └── review.py
│   └── utils/             # Helpers
│       ├── security.py    # JWT + bcrypt
│       ├── file_validator.py
│       └── rate_limiter.py
├── frontend/
│   └── app.py             # Streamlit dark-theme UI
├── prompts/
│   └── review_prompt.py   # LLM prompt engineering
├── database/
│   └── init_db.py         # MongoDB index setup script
├── tests/
│   ├── test_auth.py
│   ├── test_review.py
│   └── sample_code/       # Sample files with intentional bugs
├── .env.example
├── requirements.txt
└── README.md
```

---

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- MongoDB running locally (`mongod`)
- A **Groq API key** — [Get one free at console.groq.com](https://console.groq.com)

### 1. Clone & Setup

```bash
# Clone the repository
git clone https://github.com/yourusername/ai_smart_code_reviewer
cd ai_smart_code_reviewer

# Create a virtual environment
python -m venv venv
source venv/bin/activate   # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
# Copy the example .env file
cp .env.example .env

# Edit .env with your values
nano .env   # or use any text editor
```

**Required `.env` values:**
```env
GROQ_API_KEY=your_groq_api_key_here
MONGODB_URI=mongodb://localhost:27017
JWT_SECRET_KEY=your_super_secret_key_here   # Generate: python -c "import secrets; print(secrets.token_hex(32))"
```

### 3. Initialize MongoDB

```bash
python database/init_db.py
```

### 4. Start the Backend

```bash
# From the project root directory
uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

The API will be available at `http://127.0.0.1:8000`  
Swagger docs: `http://127.0.0.1:8000/docs`

### 5. Start the Frontend

```bash
# In a new terminal
streamlit run frontend/app.py
```

The app will open at `http://localhost:8501`

---

## 🧪 Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run specific test file
pytest tests/test_auth.py -v
pytest tests/test_review.py -v
```

---

## 📡 API Reference

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `POST` | `/auth/register` | No | Create new account |
| `POST` | `/auth/login` | No | Login, receive JWT |
| `POST` | `/review/analyze/paste` | ✅ JWT | Analyze pasted code |
| `POST` | `/review/analyze/upload` | ✅ JWT | Upload code file |
| `GET` | `/review/history` | ✅ JWT | Get review history |
| `GET` | `/review/{id}` | ✅ JWT | Get specific review |
| `DELETE` | `/review/{id}` | ✅ JWT | Delete a review |
| `POST` | `/github/analyze` | ✅ JWT | Analyze GitHub repo |
| `GET` | `/export/pdf/{id}` | ✅ JWT | Download PDF report |
| `GET` | `/docs` | No | Swagger UI |
| `GET` | `/health` | No | Health check |

---

## 🤖 AI Output Schema

The LLM always returns structured JSON:

```json
{
  "summary": "Brief overview of the code",
  "readability_feedback": "Detailed readability analysis",
  "logic_analysis": "Analysis of code logic",
  "bugs": [
    { "line": 42, "description": "Undefined variable 'reslt'", "severity": "high" }
  ],
  "improvements": [
    { "description": "Add type hints", "example": "def func(x: int) -> str:" }
  ],
  "security_issues": [
    { "description": "SQL injection via string concat", "cwe": "CWE-89" }
  ],
  "scores": {
    "readability": 7.5,
    "performance": 8.0,
    "security": 4.0,
    "maintainability": 7.0,
    "overall": 6.6
  }
}
```

---

## 🔒 Security Features

- ✅ **JWT tokens** — HS256, hardcoded algorithm, exp claim enforced
- ✅ **bcrypt** — industry-standard password hashing with unique salts
- ✅ **Rate limiting** — 5 req/min on auth, 10 req/min on review endpoints
- ✅ **File validation** — extension allowlist, 1 MB max, in-memory only (never saved to disk)
- ✅ **CORS** — strict origin allowlist, no wildcard `*`
- ✅ **Security headers** — `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, CSP
- ✅ **Input validation** — Pydantic models on all endpoints
- ✅ **GitHub SSRF protection** — strict regex validation on repo URLs
- ✅ **Generic auth errors** — prevents user enumeration attacks
- ✅ **Ownership checks** — users can only access their own reviews
- ✅ **Result caching** — SHA-256 hash prevents redundant LLM calls, ensures score consistency

---

## 🎯 Supported Languages

| Language | Extension | Notes |
|---|---|---|
| Python | `.py` | Full support |
| JavaScript | `.js` | Full support |
| Java | `.java` | Full support |
| C++ | `.cpp` | Full support |

---

## 💡 Interview Tips

If asked about this project in an interview, you can explain:

1. **Why FastAPI?** — Async-first, automatic Swagger docs, Pydantic validation, Python typing
2. **Why Groq?** — Fastest LLM inference (Llama3 at 800+ tokens/sec), free tier available
3. **Why Motor (not PyMongo)?** — Motor is async-compatible with FastAPI; PyMongo is synchronous
4. **Why bcrypt?** — Memory-hard hashing algorithm specifically designed for passwords
5. **What is prompt engineering?** — Crafting precise system+user prompts to get structured JSON from LLMs
6. **How do you prevent SQL injection in MongoDB?** — Motor's document-based API doesn't interpolate strings into queries
7. **What is rate limiting?** — Preventing abuse by limiting requests per time window per IP

---

## 📦 Tech Stack Summary

| Technology | Purpose |
|---|---|
| FastAPI | REST API backend |
| Uvicorn | ASGI server |
| Streamlit | Web frontend |
| MongoDB + Motor | Async database |
| Groq API | LLM inference (llama3-70b) |
| python-jose | JWT tokens |
| passlib[bcrypt] | Password hashing |
| SlowAPI | Rate limiting |
| ReportLab | PDF generation |
| Plotly | Radar/spider charts |
| Pygments | Syntax highlighting |

---

## 📝 License

MIT License — Free to use, modify, and distribute.

---

<div align="center">
Built with ❤️ using Groq, FastAPI, and Streamlit
</div>
