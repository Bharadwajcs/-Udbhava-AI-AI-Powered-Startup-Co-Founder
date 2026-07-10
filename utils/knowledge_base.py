"""
knowledge_base.py
─────────────────
Persistent ChromaDB-backed knowledge base for Udbhava AI RAG.

Responsibilities:
  • Maintain a local Chroma collection of startup/business documents.
  • Accept plain-text, PDF, and DOCX uploads.
  • Expose add / query / delete / list operations.
  • Seed the collection with built-in startup knowledge on first run.
"""

import hashlib
import logging
import os
from pathlib import Path
from typing import Any, Optional

import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

from config.settings import KB_PERSIST_DIR, KB_EMBEDDING_MODEL, KB_COLLECTION_NAME, KB_TOP_K

logger = logging.getLogger(__name__)

# ── Embedding function (local, no API key needed) ─────────────────────────────
_embedding_fn = SentenceTransformerEmbeddingFunction(model_name=KB_EMBEDDING_MODEL)


def _get_collection() -> chromadb.Collection:
    """Return (or create) the persistent Chroma collection."""
    client = chromadb.PersistentClient(path=KB_PERSIST_DIR)
    return client.get_or_create_collection(
        name=KB_COLLECTION_NAME,
        embedding_function=_embedding_fn,
        metadata={"hnsw:space": "cosine"},
    )


# ── Public API ────────────────────────────────────────────────────────────────

def add_document(
    text: str,
    source: str,
    category: str = "general",
    doc_id: Optional[str] = None,
) -> str:
    """
    Add a document to the knowledge base.

    Long documents are automatically chunked into ~500-token passages.

    Args:
        text:     Full document text.
        source:   Human-readable source label (e.g. "Startup India Policy 2024").
        category: Topic tag  (e.g. "policy", "methodology", "market").
        doc_id:   Optional stable ID; auto-generated from content hash if omitted.

    Returns:
        The root document ID (first chunk).
    """
    chunks = _chunk_text(text, chunk_size=500, overlap=50)
    collection = _get_collection()

    root_id = doc_id or _content_id(text)
    ids, docs, metas = [], [], []

    for i, chunk in enumerate(chunks):
        cid = f"{root_id}_chunk{i}"
        ids.append(cid)
        docs.append(chunk)
        metas.append({"source": source, "category": category, "chunk": i, "root_id": root_id})

    # Upsert so re-adding the same document is idempotent
    collection.upsert(ids=ids, documents=docs, metadatas=metas)
    logger.info("[KB] Added '%s' → %d chunks (root_id=%s)", source, len(chunks), root_id)
    return root_id


def query(
    query_text: str,
    n_results: int = KB_TOP_K,
    category_filter: Optional[str] = None,
) -> list[dict[str, Any]]:
    """
    Semantic search over the knowledge base.

    Returns a list of dicts:
        [{"text": ..., "source": ..., "category": ..., "score": ...}]
    """
    collection = _get_collection()
    if collection.count() == 0:
        return []

    where = {"category": category_filter} if category_filter else None
    try:
        results = collection.query(
            query_texts=[query_text],
            n_results=min(n_results, collection.count()),
            where=where,
            include=["documents", "metadatas", "distances"],
        )
    except Exception as exc:
        logger.warning("[KB] Query error: %s", exc)
        return []

    hits = []
    docs      = results["documents"][0]
    metas     = results["metadatas"][0]
    distances = results["distances"][0]

    for doc, meta, dist in zip(docs, metas, distances):
        hits.append({
            "text":     doc,
            "source":   meta.get("source", "Unknown"),
            "category": meta.get("category", "general"),
            "score":    round(1 - dist, 4),   # cosine similarity
        })

    # Sort by relevance (highest score first)
    hits.sort(key=lambda x: x["score"], reverse=True)
    return hits


def list_documents() -> list[dict]:
    """Return a deduplicated list of all document sources in the KB."""
    collection = _get_collection()
    if collection.count() == 0:
        return []
    results = collection.get(include=["metadatas"])
    seen: dict[str, dict] = {}
    for meta in results["metadatas"]:
        rid = meta.get("root_id", meta.get("source", "?"))
        if rid not in seen:
            seen[rid] = {
                "root_id":  rid,
                "source":   meta.get("source", "Unknown"),
                "category": meta.get("category", "general"),
            }
    return list(seen.values())


def delete_document(root_id: str) -> int:
    """Delete all chunks belonging to a document by root_id. Returns number deleted."""
    collection = _get_collection()
    results = collection.get(where={"root_id": root_id}, include=["metadatas"])
    ids = results.get("ids", [])
    if ids:
        collection.delete(ids=ids)
    logger.info("[KB] Deleted %d chunks for root_id=%s", len(ids), root_id)
    return len(ids)


def count() -> int:
    """Return total number of chunks in the collection."""
    return _get_collection().count()


# ── Text chunking ─────────────────────────────────────────────────────────────

def _chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
    """Split text into overlapping word-count windows."""
    words = text.split()
    if len(words) <= chunk_size:
        return [text.strip()]
    chunks = []
    start = 0
    while start < len(words):
        end = min(start + chunk_size, len(words))
        chunks.append(" ".join(words[start:end]))
        start += chunk_size - overlap
    return chunks


def _content_id(text: str) -> str:
    return hashlib.md5(text.encode()).hexdigest()[:16]


# ── Document file parsers ─────────────────────────────────────────────────────

def parse_pdf(path: str) -> str:
    """Extract text from a PDF file."""
    try:
        from pypdf import PdfReader
        reader = PdfReader(path)
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    except ImportError:
        logger.warning("[KB] pypdf not installed — cannot parse PDF")
        return ""


def parse_docx(path: str) -> str:
    """Extract text from a DOCX file."""
    try:
        from docx import Document
        doc = Document(path)
        return "\n".join(p.text for p in doc.paragraphs if p.text.strip())
    except ImportError:
        logger.warning("[KB] python-docx not installed — cannot parse DOCX")
        return ""


# ── Seed knowledge base on first run ─────────────────────────────────────────

SEED_DOCUMENTS: list[dict] = [
    {
        "source": "Lean Startup Methodology (Eric Ries)",
        "category": "methodology",
        "text": """
The Lean Startup methodology is based on the Build-Measure-Learn feedback loop.
Startups should create a Minimum Viable Product (MVP) to test hypotheses quickly.
Validated learning is the measure of startup progress.
Pivot or persevere decisions should be data-driven, not intuition-based.
Key metrics: Customer Acquisition Cost (CAC), Lifetime Value (LTV), churn rate, activation rate.
The goal is to reduce the time through the feedback loop, not to maximise production.
Product-Market Fit (PMF) is the moment when a product satisfies strong market demand.
""",
    },
    {
        "source": "Business Model Canvas (Osterwalder & Pigneur)",
        "category": "methodology",
        "text": """
The Business Model Canvas has 9 building blocks:
1. Customer Segments — who are we creating value for?
2. Value Propositions — what value do we deliver to the customer?
3. Channels — how do we reach our customers?
4. Customer Relationships — what type of relationship do we establish?
5. Revenue Streams — for what value are our customers willing to pay?
6. Key Resources — what assets does our value proposition require?
7. Key Activities — what activities does our value proposition require?
8. Key Partnerships — who are our key partners and suppliers?
9. Cost Structure — what are the most important costs in our business model?
Freemium, subscription, transaction fee, licensing, advertising are common revenue models.
""",
    },
    {
        "source": "Startup India Policy Overview",
        "category": "policy",
        "text": """
Startup India is a flagship initiative of the Government of India.
Eligibility: Entity incorporated/registered in India for less than 10 years, annual turnover not exceeding INR 100 crore.
Key benefits: Tax exemption for 3 consecutive years, 80% rebate on patent fees, self-certification for 9 labour and environmental laws.
DPIIT recognition is required. Applications at startupindia.gov.in.
Fund of Funds: SIDBI manages a Rs 10,000 crore Fund of Funds for Startups (FFS).
Atal Innovation Mission (AIM): Supports incubators and innovation hubs across India.
Startup India Seed Fund Scheme (SISFS): Up to Rs 50 lakh for proof-of-concept, prototype development.
National Startup Awards recognise and reward the innovation ecosystem.
State startup policies vary — Karnataka, Maharashtra, Telangana, and Gujarat have strong ecosystems.
""",
    },
    {
        "source": "IBM watsonx.ai Documentation",
        "category": "technical",
        "text": """
IBM watsonx.ai is an enterprise AI studio for working with foundation models, generative AI, and machine learning.
Key Granite models: granite-3-3-8b-instruct (chat/reasoning), granite-code (code generation).
The ibm-watsonx-ai Python SDK supports ModelInference for text generation.
Key parameters: max_new_tokens, temperature, top_p, stop_sequences, decoding_method (greedy/sample).
IBM watsonx Orchestrate automates workflows using AI agents and existing tools.
IBM Cloud Code Engine is a fully managed serverless platform for containerised workloads.
WatsonX Data provides open, hybrid, governed data store built on lakehouse architecture.
IBM Cloud Object Storage (COS) is recommended for storing documents and model artifacts.
Watson Discovery provides AI-powered search and text analytics over documents.
""",
    },
    {
        "source": "Seed & Series A Funding Guide",
        "category": "funding",
        "text": """
Pre-seed funding: Typically $50K–$500K from founders, friends/family, angels. Used for idea validation and MVP.
Seed funding: $500K–$3M. From angel investors, micro-VCs, accelerators like Y Combinator. Requires traction metrics.
Series A: $3M–$15M. From institutional VCs. Requires proven product-market fit and revenue growth.
Key metrics investors look for: MRR/ARR growth, CAC:LTV ratio (>3:1), churn rate (<5% monthly), NPS (>50).
Pitch deck must-haves: Problem, Solution, Market size, Traction, Team, Business model, Financials, Ask.
Y Combinator batch acceptance rate is under 2%. Apply at ycombinator.com.
Indian accelerators: T-Hub (Hyderabad), NASSCOM 10000 Startups, IIM-A CIIE.CO, iStart Rajasthan.
SAFE notes are common in early-stage US funding. Convertible notes are used in India.
Government grants in India: BIRAC grants for biotech, DST-NIDHI for deep tech, MSME schemes.
""",
    },
    {
        "source": "AI Startup Market Trends 2024–2025",
        "category": "market",
        "text": """
The global AI market is valued at $214 billion in 2024 and expected to reach $1 trillion by 2030 (CAGR ~35%).
Generative AI investment reached $29.1 billion globally in 2023 (CB Insights).
Key AI startup sectors: Healthcare AI, Legal AI, Education AI, AgriTech AI, FinTech AI.
India has 1,300+ AI startups and is the 3rd largest AI startup ecosystem globally.
Top funded AI startup areas: LLM applications, computer vision, AI agents, AI infrastructure.
Enterprise adoption of LLMs grew 3x in 2024. RAG (Retrieval-Augmented Generation) is the dominant deployment pattern.
IBM Granite, Llama 3, Mistral, Gemini, Claude are leading open/commercial foundation models.
AI agent frameworks (LangChain, AutoGen, CrewAI) are enabling multi-agent systems at scale.
Edge AI is growing — on-device inference reducing cloud dependency.
Regulation: EU AI Act came into force 2024. India's Digital Personal Data Protection Act (DPDPA) enacted 2023.
""",
    },
    {
        "source": "Technical Architecture Best Practices for Startups",
        "category": "technical",
        "text": """
Start with a monolith, migrate to microservices at scale (Fowler's Strangler Fig pattern).
Database-per-service pattern for microservices; shared database acceptable for early-stage monolith.
Use PostgreSQL for relational data, MongoDB for flexible schemas, Redis for caching.
Vector databases (ChromaDB, Pinecone, Weaviate, Qdrant) for semantic search and RAG pipelines.
12-Factor App methodology: codebase, dependencies, config, backing services, build/release/run, stateless processes.
CI/CD pipelines: GitHub Actions, GitLab CI, Jenkins. Container orchestration: Kubernetes.
API Gateway patterns: Kong, AWS API Gateway, IBM API Connect.
Security: JWT for stateless auth, OAuth2 for social login, HTTPS everywhere, secrets in vault (HashiCorp/IBM Secrets Manager).
Observability stack: Prometheus (metrics), Grafana (dashboards), OpenTelemetry (tracing), ELK Stack (logging).
Cloud-native on IBM Cloud: Code Engine (serverless containers), IBM Kubernetes Service, IBM Cloud Databases.
""",
    },
    {
        "source": "Go-To-Market Strategy Framework",
        "category": "strategy",
        "text": """
GTM strategy defines how a company brings its product to market and acquires customers.
Core GTM motions: Product-Led Growth (PLG), Sales-Led Growth (SLG), Community-Led Growth (CLG).
PLG companies: Slack, Figma, Notion — product is the primary acquisition channel (freemium, trials).
ICP (Ideal Customer Profile): Define by industry, company size, job title, pain points, tech stack.
Customer journey stages: Awareness → Interest → Consideration → Intent → Purchase → Retention → Advocacy.
Channels: Content marketing (SEO/blog), social media (LinkedIn B2B, Instagram B2C), paid ads, partnerships, events.
India-specific GTM: WhatsApp marketing, regional language content, Tier 2/3 city expansion, CSC (Common Service Centres).
Partnership-led growth: System integrators, resellers, app marketplaces (AWS Marketplace, IBM catalog).
Product Hunt launch, Hacker News "Show HN", AppSumo for SaaS — effective low-cost launch channels.
""",
    },
    {
        "source": "Investor Pitch Deck Best Practices (YC, Sequoia)",
        "category": "funding",
        "text": """
YC recommended pitch structure: Company purpose, Problem, Solution, Why now, Market size, Competition, Product, Business model, Team, Traction, Financials.
Sequoia pitch template emphasises: Purpose, Problem, Solution (insight), Why now, Market, Competition, Product, Business model, Team.
Elevator pitch formula: [Company] is building [product] for [customer] to [solve problem] unlike [alternative] because [unique insight].
Key slides: Executive summary (1 slide), Problem (1–2 slides), Solution demo (2–3 slides), Market size TAM/SAM/SOM, Traction metrics, Team bios.
Common mistakes: Overestimating market, ignoring competition, no clear monetisation, founder-only team, no traction.
Financial projections: Show 3-year P&L. Year 1 should be grounded; year 3 can be aspirational. Bottom-up is preferred.
Use of funds: Be specific (e.g., 40% engineering, 30% marketing, 20% ops, 10% legal/compliance).
""",
    },
    {
        "source": "Product Development Best Practices",
        "category": "methodology",
        "text": """
Jobs-to-be-Done (JTBD) framework: Understand what job customers hire your product to do.
OKRs (Objectives and Key Results): Google, Spotify, Intel use OKRs for product alignment.
North Star Metric: One metric that best captures the core value your product delivers to customers.
Examples: Airbnb (nights booked), Facebook (DAU), Slack (messages sent), Spotify (time spent listening).
Discovery vs Delivery: Dual-track agile separates product discovery from delivery sprints.
User story mapping: Helps visualise the full user journey and prioritise MVP features.
Sprint 0: Environment setup, architecture decisions, team processes before development starts.
Design thinking phases: Empathise → Define → Ideate → Prototype → Test.
Technical debt: Budget 20% of each sprint for refactoring and technical debt reduction.
Release strategy: Feature flags, canary releases, A/B testing, blue-green deployments.
""",
    },
]


def seed_knowledge_base(force: bool = False) -> int:
    """
    Seed the knowledge base with built-in documents on first run.
    Skips seeding if the collection already has data (unless force=True).

    Returns the number of documents added.
    """
    if count() > 0 and not force:
        logger.info("[KB] Collection already seeded (%d chunks) — skipping.", count())
        return 0

    added = 0
    for doc in SEED_DOCUMENTS:
        add_document(
            text=doc["text"].strip(),
            source=doc["source"],
            category=doc["category"],
        )
        added += 1

    logger.info("[KB] Seeded %d documents into knowledge base.", added)
    return added
