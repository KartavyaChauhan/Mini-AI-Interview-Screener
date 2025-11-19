# 🚀 Mini AI Interview Screener

A high-performance backend service that automates candidate evaluation. It uses **Meta's Llama 3.3 (via Groq)** to analyze technical answers and provides a scoring/ranking system.

## ✨ Key Features
- **Real-time Evaluation**: Scores answers (1-5), generates summaries, and provides actionable feedback.
- **Smart Ranking**: Sorts candidates by technical competency.
- **Fault Tolerance**: Includes a **"Mock Mode"** fallback system. If the AI provider goes down or API keys are missing, the system switches to a heuristic algorithm so the service never crashes.
- **Hybrid Input Handling**: Accepts both strict JSON and raw text inputs to maximize compatibility.

---

## 🛠️ Tech Stack & Decision Rationale

### 1. Backend: FastAPI (Python)
* **Decision:** Chosen over Flask/Express for its native **async support** (crucial for handling LLM network requests) and **Pydantic** data validation.
* **Benefit:** Pydantic ensures the AI's output is always cleaned and normalized into strict JSON before reaching the frontend, preventing UI crashes.

### 2. AI Engine: Llama 3.3-70B (via Groq)
* **Decision:** The assignment requested an **Open Source** model. Llama 3.3 is currently the state-of-the-art open model.
* **Why Groq?** Standard LLM APIs have high latency (2-5s). Groq's LPU inference engine delivers responses in **sub-seconds**, making the application feel instant.

---

## 🚀 Quick Start

### 1. Clone & Setup
```bash
# Clone repository
git clone <your-repo-url>
cd ai-interview-screener

# Create Virtual Environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate

# Activate (Mac/Linux)
source venv/bin/activate

# Install Dependencies
pip install -r requirements.txt