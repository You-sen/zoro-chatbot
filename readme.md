# 📌 ZORO AI Chatbot

A FastAPI-based AI chatbot backend powered by **Groq LLM**, with **Redis memory** and optional **ChromaDB storage**.
Supports session-based chat history (like ChatGPT memory).

---

# 🚀 Features

* 💬 AI Chat using Groq (Llama models)
* 🧠 Session-based memory (Redis)
* 🔁 Chat history retrieval & deletion
* ⚡ FastAPI backend
* 🐳 Docker + Docker Compose support
* 📦 Optional vector DB storage (ChromaDB ready)

---

# 🏗️ Architecture

```
User
  ↓
FastAPI (Routes)
  ↓
Chat Service (AI Layer)
  ↓
Groq LLM API
  ↓
Response
  ↓
Redis (Memory Storage)
```

### Components

* **Routes (`app/routes/`)**
  Handles HTTP requests (`/chat`, `/history`)

* **AI Service (`app/services/ai.py`)**
  Handles:

  * prompt building
  * calling Groq API
  * response generation

* **Memory Service (`app/services/memory.py`)**
  Stores:

  * chat history in Redis
  * session-based conversations

* **Schemas (`app/models/schemas.py`)**
  Defines request/response formats

---

# ⚙️ Setup Instructions

## 1. Clone the project

```bash
git clone <your-repo-url>
cd zoro-chatbot
```

---

## 2. Create virtual environment

```bash
python -m venv venv
```

Activate:

### Windows

```bash
venv\Scripts\activate
```

### Mac/Linux

```bash
source venv/bin/activate
```

---

## 3. Install dependencies

```bash
pip install -r requirements.txt
```

---

## 4. Setup environment variables

Create `.env` file:

```env
GROQ_API_KEY=your_api_key_here
MODEL=llama-3.1-8b-instant

REDIS_URL=redis://redis:6379
REDIS_DB=0
CACHE_TTL_HOURS=24
```

---

## 5. Run Redis (Docker required)

```bash
docker run -d --name redis -p 6379:6379 redis
```

---

## 6. Run the server

```bash
uvicorn app.main:app --reload --port 8085
```

---

## 7. Open API Docs

👉 Swagger UI:

```
http://localhost:8085/docs
```

---

# 🐳 Run with Docker (Recommended)

## Build and start services

```bash
docker compose up --build
```

---

## Stop services

```bash
docker compose down
```

---

# 📡 API Documentation

## 💬 Chat API

### POST `/chat/`

Send a message to AI.

### Request

```json
{
  "session_id": "user123",
  "message": "Hello!"
}
```

### Response

```json
{
  "response": "Hello! How can I help you?"
}
```

---

## 📜 Get Chat History

### GET `/chat/history/{session_id}`

Example:

```
/chat/history/user123
```

### Response

```json
{
  "session_id": "user123",
  "history": [
    {
      "message": "Hello",
      "response": "Hi there!"
    }
  ]
}
```

---

## 🗑️ Delete Chat History

### DELETE `/chat/history/{session_id}`

### Response

```json
{
  "message": "Session cleared"
}
```

---

# 🧠 How Memory Works

1. Each user has a `session_id`
2. Messages are stored in Redis
3. On every request:

   * past history is loaded
   * added to prompt
   * sent to Groq
4. Response is saved back to Redis

---

# 📦 Tech Stack

* FastAPI
* Groq LLM (Llama 3)
* Redis (memory storage)
* Docker
* Python 3.11

---

# ⚠️ Important Notes

* Never commit `.env` file
* Always use `.env.example` for sharing
* Redis must be running before API requests
* Ensure Groq API key is valid

---

# 🔥 Future Improvements

* Streaming responses (ChatGPT-like typing)
* RAG with ChromaDB
* User authentication
* Multi-agent AI system
* Deployment on cloud (AWS / Render / VPS)

---


