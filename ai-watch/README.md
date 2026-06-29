# 🤖 AI Watch — Automated AI Research Dashboard

> A live intelligence dashboard that scrapes **ArXiv**, **HuggingFace**, and **Reddit**, then summarizes every item with an LLM — giving you a curated daily feed of what's moving in AI/ML research.

[![Live Demo](https://img.shields.io/badge/🚀_Live_Demo-HuggingFace_Spaces-yellow?style=for-the-badge)](https://huggingface.co/spaces/yourusername/ai-watch)
[![Python](https://img.shields.io/badge/Python-3.10+-blue?style=for-the-badge&logo=python)](https://python.org)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.35+-red?style=for-the-badge&logo=streamlit)](https://streamlit.io)
[![Groq](https://img.shields.io/badge/LLM-Groq_/_LLaMA_3.1-orange?style=for-the-badge)](https://groq.com)

---

## ✨ Features

| Feature | Details |
|---|---|
| **Multi-source scraping** | ArXiv (cs.AI, cs.LG, cs.CL) · HuggingFace daily papers & trending models · Reddit (r/MachineLearning, r/LocalLLaMA, r/artificial, r/singularity) |
| **LLM summaries** | Each item summarized in 2-3 sentences by LLaMA 3.1 via Groq API |
| **Smart caching** | 30-minute TTL cache — no redundant API calls |
| **Live filters** | Search by keyword, filter by source, toggle sources on/off |
| **Configurable volume** | Slider controls per source (2–20 results) |
| **Zero-cost deployment** | HuggingFace Spaces free tier |

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────┐
│                   Streamlit UI (app.py)              │
│  Sidebar config → Source tabs → Search/filter       │
└────────────┬────────────────────────────────────────┘
             │
     ┌───────▼────────┐
     │  scrapers/      │   Fetch raw data (no auth needed for ArXiv/HF)
     │  arxiv_scraper  │──→ feedparser (Atom feed)
     │  hf_scraper     │──→ HuggingFace public API
     │  reddit_scraper │──→ Reddit public JSON API
     └───────┬────────┘
             │
     ┌───────▼────────┐
     │  llm/           │   Groq API → LLaMA 3.1-8B-Instant
     │  summarizer.py  │   Batch processing with rate-limit delay
     └───────┬────────┘
             │
     ┌───────▼────────┐
     │  utils/cache.py │   In-memory TTL cache (30 min)
     └────────────────┘
```

---

## 🚀 Quick Start

### 1. Clone & install

```bash
git clone https://github.com/yourusername/ai-watch.git
cd ai-watch
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
```

### 2. Set your API key

```bash
cp .env.example .env
# Edit .env and add your GROQ_API_KEY
```

Get a free Groq API key at [console.groq.com](https://console.groq.com) (no credit card required).

### 3. Run locally

```bash
streamlit run app.py
```

Open [http://localhost:8501](http://localhost:8501) 🎉

---

## 🌐 Deploy to HuggingFace Spaces

1. **Create a new Space** at [huggingface.co/new-space](https://huggingface.co/new-space)
   - SDK: **Streamlit**
   - Visibility: Public

2. **Push your code:**

```bash
git remote add space https://huggingface.co/spaces/yourusername/ai-watch
git push space main
```

3. **Set your secret** in the Space settings:
   - Key: `GROQ_API_KEY`
   - Value: your Groq key

The dashboard will be live at `https://huggingface.co/spaces/yourusername/ai-watch`.

---

## 📁 Project Structure

```
ai-watch/
├── app.py                  # Streamlit entry point
├── requirements.txt
├── .env.example
├── scrapers/
│   ├── arxiv_scraper.py    # ArXiv Atom feed parser
│   ├── hf_scraper.py       # HuggingFace API client
│   └── reddit_scraper.py   # Reddit public JSON API
├── llm/
│   └── summarizer.py       # Groq LLaMA summarization pipeline
└── utils/
    └── cache.py             # In-memory TTL cache
```

---

## 🛠️ Tech Stack

- **Frontend**: Streamlit + custom CSS (dark theme, card layout)
- **Scrapers**: `feedparser`, `requests` — no auth required for ArXiv/HF
- **LLM**: [Groq](https://groq.com) API with `llama-3.1-8b-instant` — free tier, ultra-fast inference
- **Caching**: Custom in-memory TTL cache (30-minute refresh cycle)
- **Deployment**: HuggingFace Spaces (free)

---

## 🔑 Environment Variables

| Variable | Required | Description |
|---|---|---|
| `GROQ_API_KEY` | Yes (for summaries) | Groq API key — get free at console.groq.com |
| `REDDIT_USER_AGENT` | No | Custom user agent string for Reddit requests |

---

## 🧩 Extending the Project

Some ideas to go further:

- **Add more sources**: GitHub Trending, Papers With Code, Twitter/X API
- **Persistent storage**: Save items to SQLite or PostgreSQL, add historical browsing
- **Email digest**: Schedule a daily summary email via SendGrid
- **Semantic search**: Embed items with `sentence-transformers`, search by meaning
- **Topic clustering**: Group papers by theme automatically with k-means or BERTopic

---

## 👤 Author

**Mathyas Haddadou** — M1 Informatique (Data/IA), Université de Lorraine  
[LinkedIn](https://linkedin.com/in/yourusername) · [GitHub](https://github.com/yourusername)

---

## 📄 License

MIT — free to use, fork, and extend.
