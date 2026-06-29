"""
AI Watch — Automated AI Research Dashboard
Streamlit app: scrapes ArXiv, HuggingFace, Reddit → summarizes with LLM → displays.
"""

import os
import time
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

from scrapers import fetch_arxiv_papers, fetch_hf_daily_papers, fetch_hf_trending_models, fetch_reddit_posts
from llm import summarize_batch
from utils.cache import clear_all, cache_age, format_age, get, set

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="AI Watch",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ─────────────────────────────────────────────────────────────────
st.markdown("""
<style>
  /* Global */
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

  html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

  /* Hide default Streamlit footer */
  footer { visibility: hidden; }

  /* Cards */
  .card {
    background: #0f1117;
    border: 1px solid #1e2130;
    border-radius: 12px;
    padding: 18px 20px;
    margin-bottom: 14px;
    transition: border-color 0.2s ease;
  }
  .card:hover { border-color: #3d5afe; }

  .card-source {
    font-family: 'JetBrains Mono', monospace;
    font-size: 11px;
    font-weight: 500;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    padding: 3px 8px;
    border-radius: 4px;
    margin-right: 8px;
  }
  .src-arxiv    { background: #1a2744; color: #5c8aff; border: 1px solid #1e3a6e; }
  .src-hf       { background: #1a2a1a; color: #4caf50; border: 1px solid #2a4a2a; }
  .src-hfpaper  { background: #2a1a2a; color: #ab47bc; border: 1px solid #4a2a4a; }
  .src-reddit   { background: #2a1a1a; color: #ff7043; border: 1px solid #4a2a2a; }

  .card-title {
    font-size: 15px;
    font-weight: 600;
    color: #e8eaf6;
    margin: 10px 0 6px;
    line-height: 1.4;
  }
  .card-meta {
    font-size: 12px;
    color: #5c6478;
    margin-bottom: 10px;
  }
  .card-summary {
    font-size: 13.5px;
    color: #9fa8c4;
    line-height: 1.65;
    margin-bottom: 12px;
  }
  .card-abstract {
    font-size: 12.5px;
    color: #626880;
    line-height: 1.6;
    border-left: 2px solid #1e2130;
    padding-left: 12px;
    margin-bottom: 12px;
  }
  .card-link {
    font-size: 12px;
    color: #3d5afe;
    text-decoration: none;
    font-weight: 500;
  }
  .card-link:hover { color: #7c8fff; }

  .badge {
    display: inline-block;
    font-size: 11px;
    padding: 2px 7px;
    border-radius: 20px;
    background: #1e2130;
    color: #5c6478;
    margin-right: 4px;
    font-family: 'JetBrains Mono', monospace;
  }

  /* Metric tiles */
  .metric-tile {
    background: #0f1117;
    border: 1px solid #1e2130;
    border-radius: 10px;
    padding: 14px 16px;
    text-align: center;
  }
  .metric-val  { font-size: 28px; font-weight: 700; color: #e8eaf6; }
  .metric-label { font-size: 12px; color: #5c6478; margin-top: 2px; }

  /* Hero */
  .hero-title {
    font-size: 32px;
    font-weight: 700;
    background: linear-gradient(135deg, #3d5afe 0%, #7c4dff 50%, #00b0ff 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
  }
  .hero-sub { font-size: 15px; color: #5c6478; margin-top: 4px; }

  /* Status dot */
  .dot-live { display: inline-block; width: 8px; height: 8px; border-radius: 50%;
    background: #4caf50; margin-right: 6px; animation: pulse 2s infinite; }
  @keyframes pulse {
    0%,100% { opacity: 1; } 50% { opacity: 0.4; }
  }
</style>
""", unsafe_allow_html=True)


# ── Helpers ───────────────────────────────────────────────────────────────────
SOURCE_CLASS = {
    "ArXiv": "src-arxiv",
    "HuggingFace": "src-hf",
    "HuggingFace Papers": "src-hfpaper",
}


def source_class(source: str) -> str:
    if source.startswith("r/"):
        return "src-reddit"
    return SOURCE_CLASS.get(source, "src-hf")


def render_card(item: dict, show_abstract: bool = False) -> None:
    src = item.get("source", "")
    cls = source_class(src)
    title = item.get("title", "")
    meta_parts = []
    if item.get("authors"):
        meta_parts.append(f"✍ {item['authors']}")
    if item.get("published"):
        meta_parts.append(f"📅 {item['published']}")
    if item.get("score"):
        meta_parts.append(f"▲ {item['score']:,}")
    if item.get("num_comments"):
        meta_parts.append(f"💬 {item['num_comments']}")
    if item.get("upvotes"):
        meta_parts.append(f"👍 {item['upvotes']}")

    summary = item.get("summary", item.get("abstract", ""))
    url = item.get("url", "#")
    category = item.get("category", "")

    abstract_html = ""
    if show_abstract and item.get("abstract") and item["abstract"] != summary:
        abstract_html = f'<div class="card-abstract">{item["abstract"][:400]}{"..." if len(item.get("abstract",""))>400 else ""}</div>'

    badge_html = f'<span class="badge">{category}</span>' if category else ""

    st.markdown(f"""
    <div class="card">
      <div>
        <span class="card-source {cls}">{src}</span>
        {badge_html}
      </div>
      <div class="card-title">{title}</div>
      <div class="card-meta">{" &nbsp;·&nbsp; ".join(meta_parts)}</div>
      <div class="card-summary">{summary}</div>
      {abstract_html}
      <a class="card-link" href="{url}" target="_blank">Read more →</a>
    </div>
    """, unsafe_allow_html=True)


# ── Data loading ──────────────────────────────────────────────────────────────
CACHE_TTL = 1800  # 30 min


def load_data(
    include_arxiv: bool = True,
    include_hf_papers: bool = True,
    include_hf_models: bool = False,
    include_reddit: bool = True,
    arxiv_count: int = 8,
    hf_count: int = 8,
    reddit_count: int = 5,
    use_llm: bool = True,
    force_refresh: bool = False,
):
    cache_key = f"data_{include_arxiv}_{include_hf_papers}_{include_hf_models}_{include_reddit}_{arxiv_count}_{hf_count}_{reddit_count}_{use_llm}"

    if not force_refresh:
        cached = get(cache_key)
        if cached is not None:
            return cached, True  # (data, from_cache)

    items = []
    progress = st.progress(0, text="Fetching data...")

    step = 0
    total_steps = sum([include_arxiv, include_hf_papers, include_hf_models, include_reddit])
    if total_steps == 0:
        return [], False

    def advance(label):
        nonlocal step
        step += 1
        progress.progress(step / (total_steps + 1), text=label)

    if include_arxiv:
        advance("📄 Fetching ArXiv papers...")
        items += fetch_arxiv_papers(max_results=arxiv_count)

    if include_hf_papers:
        advance("🤗 Fetching HuggingFace daily papers...")
        items += fetch_hf_daily_papers(limit=hf_count)

    if include_hf_models:
        advance("🤗 Fetching HuggingFace trending models...")
        items += fetch_hf_trending_models(limit=hf_count)

    if include_reddit:
        advance("💬 Fetching Reddit posts...")
        items += fetch_reddit_posts(limit=reddit_count)

    if use_llm and items:
        progress.progress((total_steps) / (total_steps + 1), text="🧠 Summarizing with LLM...")
        items = summarize_batch(items)
    else:
        # Just copy abstract as summary
        for item in items:
            if "summary" not in item:
                item["summary"] = item.get("abstract", "")

    progress.progress(1.0, text="✅ Done!")
    time.sleep(0.5)
    progress.empty()

    set(cache_key, items, ttl=CACHE_TTL)
    return items, False


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ⚙️ Configuration")

    st.markdown("### Sources")
    inc_arxiv   = st.toggle("ArXiv Papers",       value=True)
    inc_hf_pap  = st.toggle("HF Daily Papers",    value=True)
    inc_hf_mod  = st.toggle("HF Trending Models", value=False)
    inc_reddit  = st.toggle("Reddit",             value=True)

    st.markdown("### Volume")
    arxiv_n  = st.slider("ArXiv results",   2, 20, 8, disabled=not inc_arxiv)
    hf_n     = st.slider("HuggingFace results", 2, 20, 8, disabled=not (inc_hf_pap or inc_hf_mod))
    reddit_n = st.slider("Reddit results per subreddit", 2, 10, 5, disabled=not inc_reddit)

    st.markdown("### LLM")
    use_llm = st.toggle("Enable AI summaries", value=bool(os.getenv("GROQ_API_KEY")))
    if use_llm and not os.getenv("GROQ_API_KEY"):
        st.warning("⚠️ Set GROQ_API_KEY to enable summaries.")

    st.markdown("---")
    force_refresh = st.button("🔄 Force refresh", use_container_width=True)
    if force_refresh:
        clear_all()

    st.markdown("---")
    st.markdown("### Filters")
    search_query = st.text_input("🔍 Search titles", placeholder="e.g. RAG, diffusion, LLM...")
    source_filter = st.multiselect(
        "Filter by source",
        ["ArXiv", "HuggingFace Papers", "HuggingFace", "r/MachineLearning", "r/LocalLLaMA", "r/artificial", "r/singularity"],
        default=[],
    )

    show_abstract = st.toggle("Show raw abstract", value=False)

    st.markdown("---")
    st.markdown(
        "<div style='font-size:11px;color:#5c6478;'>Built by <b>Mathyas Haddadou</b><br>"
        "Stack: Streamlit · Groq · ArXiv · HuggingFace<br>"
        "<a style='color:#3d5afe;' href='https://github.com/yourusername/ai-watch'>GitHub →</a></div>",
        unsafe_allow_html=True
    )


# ── Main content ──────────────────────────────────────────────────────────────
st.markdown('<div class="hero-title">🤖 AI Watch</div>', unsafe_allow_html=True)
st.markdown('<div class="hero-sub"><span class="dot-live"></span>Automated intelligence on AI research — updated every 30 minutes</div>', unsafe_allow_html=True)
st.markdown("<br>", unsafe_allow_html=True)

# Load data
with st.spinner(""):
    data, from_cache = load_data(
        include_arxiv=inc_arxiv,
        include_hf_papers=inc_hf_pap,
        include_hf_models=inc_hf_mod,
        include_reddit=inc_reddit,
        arxiv_count=arxiv_n,
        hf_count=hf_n,
        reddit_count=reddit_n,
        use_llm=use_llm,
        force_refresh=force_refresh,
    )

# Apply filters
filtered = data
if search_query:
    q = search_query.lower()
    filtered = [i for i in filtered if q in i.get("title", "").lower() or q in i.get("summary", "").lower()]
if source_filter:
    filtered = [i for i in filtered if i.get("source", "") in source_filter]

# ── Metrics row ──────────────────────────────────────────────────────────────
col1, col2, col3, col4, col5 = st.columns(5)
sources_in_data = list(set(i.get("source", "") for i in data))

with col1:
    st.markdown(f'<div class="metric-tile"><div class="metric-val">{len(filtered)}</div><div class="metric-label">Items shown</div></div>', unsafe_allow_html=True)
with col2:
    arxiv_count_val = sum(1 for i in data if i.get("source") == "ArXiv")
    st.markdown(f'<div class="metric-tile"><div class="metric-val">{arxiv_count_val}</div><div class="metric-label">ArXiv papers</div></div>', unsafe_allow_html=True)
with col3:
    hf_count_val = sum(1 for i in data if "HuggingFace" in i.get("source", ""))
    st.markdown(f'<div class="metric-tile"><div class="metric-val">{hf_count_val}</div><div class="metric-label">HF items</div></div>', unsafe_allow_html=True)
with col4:
    reddit_count_val = sum(1 for i in data if i.get("source", "").startswith("r/"))
    st.markdown(f'<div class="metric-tile"><div class="metric-val">{reddit_count_val}</div><div class="metric-label">Reddit posts</div></div>', unsafe_allow_html=True)
with col5:
    status = "🟢 Cached" if from_cache else "🔵 Fresh"
    st.markdown(f'<div class="metric-tile"><div class="metric-val" style="font-size:16px;">{status}</div><div class="metric-label">Data status</div></div>', unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ── Tabs ──────────────────────────────────────────────────────────────────────
tabs = st.tabs(["🗂 All", "📄 ArXiv", "🤗 HuggingFace", "💬 Reddit"])

def render_items(items):
    if not items:
        st.info("No items match your current filters.")
        return
    for item in items:
        render_card(item, show_abstract=show_abstract)

with tabs[0]:
    render_items(filtered)

with tabs[1]:
    render_items([i for i in filtered if i.get("source") == "ArXiv"])

with tabs[2]:
    render_items([i for i in filtered if "HuggingFace" in i.get("source", "")])

with tabs[3]:
    render_items([i for i in filtered if i.get("source", "").startswith("r/")])
