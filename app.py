"""
app.py
──────
Udbhava AI — Flask application entry point.
Registers all routes, initialises CORS, and wires up the CEO Agent.
RAG-enhanced: includes endpoints for knowledge-base management and web search.
"""

import json
import logging
import os
import uuid
from datetime import datetime
from io import BytesIO
from pathlib import Path

from flask import Flask, jsonify, render_template, request, send_file, session
from flask_cors import CORS

from agents import CEOAgent
from config.settings import (
    APP_NAME,
    APP_VERSION,
    ENABLE_HISTORY,
    ENABLE_MARKDOWN_EXPORT,
    ENABLE_PDF_EXPORT,
    FLASK_DEBUG,
    FLASK_SECRET_KEY,
    PORT,
    WEB_SEARCH_ENABLED,
)
from utils.exporters import blueprint_to_markdown, blueprint_to_pdf
from utils.orchestrate_client import orchestrate
from utils import knowledge_base as kb
from utils.web_search import web_search
from utils.retriever import retrieve

# ── Logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.DEBUG if FLASK_DEBUG else logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s — %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

# ── Flask app ─────────────────────────────────────────────────────────────────
app = Flask(__name__)
app.secret_key = FLASK_SECRET_KEY
CORS(app, resources={r"/api/*": {"origins": "*"}})

# ── In-memory history store (replace with DB for production) ──────────────────
_history: dict[str, dict] = {}

# ── CEO Agent (singleton) ─────────────────────────────────────────────────────
ceo_agent = CEOAgent()


# ─────────────────────────────────────────────────────────────────────────────
# Page routes
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    """Landing page."""
    return render_template("index.html", app_name=APP_NAME, version=APP_VERSION)


@app.route("/dashboard")
def dashboard():
    """Main application dashboard."""
    return render_template("dashboard.html", app_name=APP_NAME, version=APP_VERSION)


# ─────────────────────────────────────────────────────────────────────────────
# API routes
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/api/health", methods=["GET"])
def health():
    """Health-check endpoint (used by IBM Cloud App Service probes)."""
    return jsonify({
        "status": "healthy",
        "app": APP_NAME,
        "version": APP_VERSION,
        "orchestrate": orchestrate.health_check(),
        "timestamp": datetime.utcnow().isoformat(),
    })


@app.route("/api/generate", methods=["POST"])
def generate_blueprint():
    """
    Generate a complete startup blueprint.

    Request body (JSON):
        {
            "idea": "startup idea text",
            "session_id": "optional UUID to link to existing session"
        }

    Returns:
        Full blueprint JSON object with all sections populated.
    """
    data = request.get_json(silent=True) or {}
    idea: str = (data.get("idea") or "").strip()

    if not idea:
        return jsonify({"error": "Please provide a startup idea."}), 400
    if len(idea) < 20:
        return jsonify({"error": "Idea is too short. Please describe it in more detail."}), 400

    session_id: str = data.get("session_id") or str(uuid.uuid4())

    logger.info("Blueprint request — session=%s idea=%s…", session_id, idea[:60])

    try:
        blueprint = ceo_agent.run(idea)
        blueprint["session_id"] = session_id
        blueprint["generated_at"] = datetime.utcnow().isoformat()

        # Persist to in-memory history
        if ENABLE_HISTORY:
            _history[session_id] = {
                "id": session_id,
                "idea": idea,
                "startup_name": blueprint.get("startup_name", "Startup"),
                "tagline": blueprint.get("tagline", ""),
                "overall_score": blueprint.get("scores", {}).get("overall", 0),
                "generated_at": blueprint["generated_at"],
                "blueprint": blueprint,
            }

        return jsonify({"success": True, "session_id": session_id, "blueprint": blueprint})

    except Exception as exc:
        logger.error("Blueprint generation error: %s", exc, exc_info=True)
        return jsonify({"error": f"Blueprint generation failed: {str(exc)}"}), 500


@app.route("/api/chat", methods=["POST"])
def chat():
    """
    Conversational AI chat endpoint.

    Request body (JSON):
        {
            "message": "user message",
            "history": [{"role": "user"|"assistant", "content": "..."}],
            "session_id": "optional"
        }
    """
    data = request.get_json(silent=True) or {}
    message: str = (data.get("message") or "").strip()
    history: list = data.get("history", [])

    if not message:
        return jsonify({"error": "Message cannot be empty."}), 400

    try:
        response = ceo_agent.chat(message, history)
        return jsonify({"success": True, "response": response})
    except Exception as exc:
        logger.error("Chat error: %s", exc, exc_info=True)
        return jsonify({"error": f"Chat failed: {str(exc)}"}), 500


@app.route("/api/history", methods=["GET"])
def get_history():
    """Return a summary list of past blueprint generations."""
    if not ENABLE_HISTORY:
        return jsonify({"history": []})
    summaries = [
        {
            "id": h["id"],
            "idea": h["idea"][:100],
            "startup_name": h["startup_name"],
            "tagline": h["tagline"],
            "overall_score": h["overall_score"],
            "generated_at": h["generated_at"],
        }
        for h in sorted(_history.values(), key=lambda x: x["generated_at"], reverse=True)
    ]
    return jsonify({"history": summaries})


@app.route("/api/history/<session_id>", methods=["GET"])
def get_blueprint(session_id: str):
    """Retrieve a full blueprint by session ID."""
    entry = _history.get(session_id)
    if not entry:
        return jsonify({"error": "Blueprint not found."}), 404
    return jsonify({"success": True, "blueprint": entry["blueprint"]})


@app.route("/api/export/markdown/<session_id>", methods=["GET"])
def export_markdown(session_id: str):
    """Export a blueprint as a Markdown file download."""
    if not ENABLE_MARKDOWN_EXPORT:
        return jsonify({"error": "Markdown export is disabled."}), 403

    entry = _history.get(session_id)
    if not entry:
        return jsonify({"error": "Blueprint not found."}), 404

    md = blueprint_to_markdown(entry["blueprint"])
    name = entry.get("startup_name", "blueprint").replace(" ", "_").lower()
    from io import BytesIO
    buf = BytesIO(md.encode("utf-8"))
    buf.seek(0)
    return send_file(
        buf,
        mimetype="text/markdown",
        as_attachment=True,
        download_name=f"{name}_blueprint.md",
    )


@app.route("/api/export/pdf/<session_id>", methods=["GET"])
def export_pdf(session_id: str):
    """Export a blueprint as a PDF file download."""
    if not ENABLE_PDF_EXPORT:
        return jsonify({"error": "PDF export is disabled."}), 403

    entry = _history.get(session_id)
    if not entry:
        return jsonify({"error": "Blueprint not found."}), 404

    pdf_bytes = blueprint_to_pdf(entry["blueprint"])
    name = entry.get("startup_name", "blueprint").replace(" ", "_").lower()
    from io import BytesIO
    buf = BytesIO(pdf_bytes)
    buf.seek(0)
    return send_file(
        buf,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"{name}_blueprint.pdf",
    )


@app.route("/api/orchestrate/status", methods=["GET"])
def orchestrate_status():
    """Return watsonx Orchestrate connection status."""
    return jsonify(orchestrate.health_check())


# ─────────────────────────────────────────────────────────────────────────────
# Knowledge Base (RAG) endpoints
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/api/kb/documents", methods=["GET"])
def kb_list_documents():
    """List all documents in the knowledge base."""
    try:
        docs = kb.list_documents()
        return jsonify({"success": True, "documents": docs, "total_chunks": kb.count()})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@app.route("/api/kb/documents", methods=["POST"])
def kb_add_document():
    """
    Add a document to the knowledge base.

    Accepts multipart/form-data (file upload) OR JSON body:
        JSON: {"text": "...", "source": "...", "category": "..."}
        File: form field 'file' + form fields 'source', 'category'
    """
    try:
        # ── File upload ────────────────────────────────────────────────────
        if request.files.get("file"):
            file = request.files["file"]
            source   = request.form.get("source", file.filename or "Uploaded Document")
            category = request.form.get("category", "general")
            filename = (file.filename or "").lower()

            if filename.endswith(".pdf"):
                import tempfile, os
                with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
                    file.save(tmp.name)
                    text = kb.parse_pdf(tmp.name)
                os.unlink(tmp.name)
            elif filename.endswith(".docx"):
                import tempfile, os
                with tempfile.NamedTemporaryFile(delete=False, suffix=".docx") as tmp:
                    file.save(tmp.name)
                    text = kb.parse_docx(tmp.name)
                os.unlink(tmp.name)
            else:
                # Plain text / markdown
                text = file.read().decode("utf-8", errors="ignore")

            if not text.strip():
                return jsonify({"error": "No text extracted from file."}), 400
        else:
            # ── JSON body ──────────────────────────────────────────────────
            data     = request.get_json(silent=True) or {}
            text     = (data.get("text") or "").strip()
            source   = data.get("source", "Manual Entry")
            category = data.get("category", "general")

            if not text:
                return jsonify({"error": "text field is required."}), 400

        doc_id = kb.add_document(text=text, source=source, category=category)
        return jsonify({
            "success": True,
            "doc_id":  doc_id,
            "source":  source,
            "category": category,
            "chunks":  len(kb._chunk_text(text)),
        }), 201

    except Exception as exc:
        logger.error("KB add error: %s", exc, exc_info=True)
        return jsonify({"error": str(exc)}), 500


@app.route("/api/kb/documents/<doc_id>", methods=["DELETE"])
def kb_delete_document(doc_id: str):
    """Delete a document from the knowledge base by root_id."""
    try:
        deleted = kb.delete_document(doc_id)
        return jsonify({"success": True, "chunks_deleted": deleted})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@app.route("/api/kb/search", methods=["POST"])
def kb_search():
    """
    Semantic search over the knowledge base.

    Body: {"query": "...", "category": null, "n": 5}
    """
    data     = request.get_json(silent=True) or {}
    query    = (data.get("query") or "").strip()
    category = data.get("category")
    n        = int(data.get("n", 5))

    if not query:
        return jsonify({"error": "query is required."}), 400

    results = kb.query(query, n_results=n, category_filter=category)
    return jsonify({"success": True, "results": results, "count": len(results)})


@app.route("/api/kb/seed", methods=["POST"])
def kb_seed():
    """Re-seed the knowledge base with built-in startup documents."""
    force = (request.get_json(silent=True) or {}).get("force", False)
    added = kb.seed_knowledge_base(force=bool(force))
    return jsonify({"success": True, "documents_added": added, "total_chunks": kb.count()})


@app.route("/api/kb/status", methods=["GET"])
def kb_status():
    """Return knowledge base stats."""
    try:
        docs  = kb.list_documents()
        return jsonify({
            "enabled":       True,
            "total_chunks":  kb.count(),
            "total_docs":    len(docs),
            "categories":    list({d["category"] for d in docs}),
        })
    except Exception as exc:
        return jsonify({"enabled": False, "error": str(exc)}), 500


# ─────────────────────────────────────────────────────────────────────────────
# Web Search endpoint
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/api/websearch", methods=["POST"])
def web_search_api():
    """
    Live web search proxy.

    Body: {"query": "...", "max_results": 5}
    """
    if not WEB_SEARCH_ENABLED:
        return jsonify({"error": "Web search is disabled."}), 403

    data  = request.get_json(silent=True) or {}
    query = (data.get("query") or "").strip()
    n     = min(int(data.get("max_results", 5)), 10)

    if not query:
        return jsonify({"error": "query is required."}), 400

    results = web_search(query, max_results=n)
    return jsonify({"success": True, "query": query, "results": results, "count": len(results)})


# ─────────────────────────────────────────────────────────────────────────────
# RAG retrieve endpoint (combined KB + web)
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/api/retrieve", methods=["POST"])
def rag_retrieve():
    """
    Retrieve evidence from KB + web for a given query.

    Body: {"query": "...", "category": null, "force_web": false}
    """
    data      = request.get_json(silent=True) or {}
    query     = (data.get("query") or "").strip()
    category  = data.get("category")
    force_web = bool(data.get("force_web", False))

    if not query:
        return jsonify({"error": "query is required."}), 400

    evidence = retrieve(query_text=query, category=category, force_web=force_web)
    # Remove large raw objects to keep response lean
    return jsonify({
        "success":    True,
        "kb_hits":    evidence.get("kb_hits", []),
        "web_hits":   evidence.get("web_hits", []),
        "sources":    evidence.get("sources", []),
        "used_web":   evidence.get("used_web", False),
    })


# ─────────────────────────────────────────────────────────────────────────────
# Error handlers
# ─────────────────────────────────────────────────────────────────────────────

@app.errorhandler(404)
def not_found(e):
    return jsonify({"error": "Not found"}), 404


@app.errorhandler(500)
def server_error(e):
    return jsonify({"error": "Internal server error"}), 500


# ─────────────────────────────────────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    logger.info("🚀  Starting %s v%s on port %d", APP_NAME, APP_VERSION, PORT)
    logger.info("    Orchestrate: %s", "ENABLED" if orchestrate.enabled else "DISABLED (fallback mode)")
    logger.info("    RAG KB: %d chunks loaded", kb.count())
    logger.info("    Web Search: %s", "ENABLED" if WEB_SEARCH_ENABLED else "DISABLED")
    app.run(host="0.0.0.0", port=PORT, debug=FLASK_DEBUG)
