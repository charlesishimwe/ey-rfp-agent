from __future__ import annotations

import csv
import io
import json
import hashlib
import time
import logging
import re
import inspect
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st
from pypdf import PdfReader

from src.multi_rfp import run_multi_rfp

ROOT = Path(__file__).resolve().parent
OUTPUT_ROOT = ROOT / "outputs" / "multi_rfp_batches"
LOG_ROOT = ROOT / "logs"
MAX_BYTES = 20 * 1024 * 1024

OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
LOG_ROOT.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    filename=LOG_ROOT / "rfpilot_dashboard.log",
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
logger = logging.getLogger("rfpilot.dashboard")

st.set_page_config(
    page_title="RFPILOT AI | Intelligent RFP Command Center",
    page_icon="🇨🇦",
    layout="wide",
    initial_sidebar_state="expanded",
)

css_path = ROOT / "assets" / "rfpilot.css"
if css_path.exists():
    st.markdown(css_path.read_text(encoding="utf-8"), unsafe_allow_html=True)

LANG = st.sidebar.selectbox("Interface language / Langue", ["English", "Français"])
FR = LANG == "Français"

T = {
    "nav": [
        "Mission Control",
        "RFP Workspace",
        "Portfolio",
        "Agent Intelligence",
        "Evaluation",
        "Observability",
        "Audit & Reports",
        "System",
    ],
    "nav_fr": [
        "Centre de contrôle",
        "Espace RFP",
        "Portefeuille",
        "Intelligence des agents",
        "Évaluation",
        "Observabilité",
        "Audit et rapports",
        "Système",
    ],
    "overview": "Your RFP intelligence command center",
    "overview_fr": "Votre centre de commande d'intelligence RFP",
    "workspace": "Analyze multiple RFPs in one controlled workflow.",
    "workspace_fr": "Analysez plusieurs appels d'offres dans un flux de travail contrôlé.",
    "upload": "Upload RFP documents",
    "upload_fr": "Téléverser les documents RFP",
    "run": "Run AI analysis",
    "run_fr": "Lancer l'analyse IA",
    "empty": "Upload at least one PDF or TXT file to begin.",
    "empty_fr": "Téléversez au moins un fichier PDF ou TXT pour commencer.",
    "reports": "Generated reports",
    "reports_fr": "Rapports générés",
    "no_reports": "No reports found for this batch yet.",
    "no_reports_fr": "Aucun rapport trouvé pour ce lot.",
}
NAV = T["nav_fr"] if FR else T["nav"]

def read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}

def as_dict(value: Any) -> dict:
    return value if isinstance(value, dict) else {}

def first_value(obj: Any, keys: tuple[str, ...], default=None):
    if not isinstance(obj, dict):
        return default
    for key in keys:
        value = obj.get(key)
        if value is not None:
            return value
    return default

def find_key_recursive(obj: Any, keys: tuple[str, ...]):
    if isinstance(obj, dict):
        for key in keys:
            if key in obj and obj[key] is not None:
                return obj[key]
        for value in obj.values():
            found = find_key_recursive(value, keys)
            if found is not None:
                return found
    elif isinstance(obj, list):
        for value in obj:
            found = find_key_recursive(value, keys)
            if found is not None:
                return found
    return None

def display_status(value: Any) -> str:
    if value is None:
        return "Available"
    return str(value).replace("_", " ").title()

def report_files(batch_dir: Path) -> list[Path]:
    if not batch_dir.exists():
        return []
    return sorted(
        [p for p in batch_dir.rglob("*.json") if p.is_file()],
        key=lambda p: (p.name != "analysis.json", str(p)),
    )

def load_batch(batch_dir: Path):
    summary_path = batch_dir / "batch_summary.json"
    summary = read_json(summary_path) if summary_path.exists() else {}
    files = report_files(batch_dir)
    reports = []
    for path in files:
        if path.name == "batch_summary.json":
            continue
        payload = read_json(path)
        if payload:
            reports.append((path, payload))
    return summary, reports

def score_from(payload: dict):
    score = find_key_recursive(
        payload,
        ("reviewer_score", "review_score", "ai_reviewer_score", "score"),
    )
    try:
        if isinstance(score, dict):
            score = score.get("score")
        return float(score) if score is not None else None
    except (TypeError, ValueError):
        return None

def build_portfolio_rows(summary: dict, reports: list):
    rows = []
    results = summary.get("results", []) if isinstance(summary, dict) else []
    if isinstance(results, list):
        for item in results:
            if not isinstance(item, dict):
                continue
            rows.append({
                "RFP": first_value(item, ("filename", "input_file", "document_name", "name"), "RFP document"),
                "Status": display_status(item.get("status")),
                "Reviewer score": score_from(item),
                "Details": first_value(item, ("message", "error"), ""),
            })
    if not rows:
        for path, payload in reports:
            if path.name != "analysis.json":
                continue
            rows.append({
                "RFP": first_value(payload, ("filename", "document_name", "source_file"), path.parent.name),
                "Status": display_status(first_value(payload, ("status", "review_status"), "Report generated")),
                "Reviewer score": score_from(payload),
                "Details": "",
            })
    return rows

def safe_json_bytes(payload: Any) -> bytes:
    return json.dumps(payload, ensure_ascii=False, indent=2, default=str).encode("utf-8")

def hero():
    eyebrow = "CANADIAN AI ENGINEERING • BUILT IN MONTRÉAL" if not FR else "INGÉNIERIE IA CANADIENNE • CONÇU À MONTRÉAL"
    title = "RFPILOT AI" if not FR else "RFPILOT AI"
    subtitle = (
        "From complex RFP documents to structured, reviewable AI solution intelligence."
        if not FR else
        "Des appels d'offres complexes à une intelligence de solution structurée et vérifiable."
    )
    description = (
        "A multi-agent RFP analysis workspace powered by local LLM inference, document intelligence and structured evaluation."
        if not FR else
        "Un espace d'analyse RFP multi-agents propulsé par l'inférence LLM locale, l'intelligence documentaire et l'évaluation structurée."
    )
    st.markdown(
        f"""
        <div class="rp-hero">
          <div class="rp-eyebrow">{eyebrow}</div>
          <h1>{title}</h1>
          <p style="font-size:1.08rem;color:#C4C4CD">{subtitle}</p>
          <p>{description}</p>
          <span class="rp-chip">Multi-agent AI</span>
          <span class="rp-chip">Local Ollama inference</span>
          <span class="rp-chip">PDF + TXT</span>
          <span class="rp-chip">Batch analysis</span>
          <span class="rp-chip">Evaluation & observability</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

def section(title: str, subtitle: str | None = None):
    st.markdown(f'<div class="rp-section">{title}</div>', unsafe_allow_html=True)
    if subtitle:
        st.caption(subtitle)

def metric_card(label: str, value: Any, delta: str | None = None):
    st.metric(label, value, delta=delta)

def show_agent_architecture():
    agents = [
        ("01 · Requirements Analyst", "Extracts functional and non-functional requirements, IDs and traceability."),
        ("02 · Solution Architect", "Transforms requirements into a structured solution architecture."),
        ("03 · Risk Analyst", "Identifies delivery, security, operational and implementation risks."),
        ("04 · Critic & Reviewer", "Reviews completeness, consistency and areas requiring revision."),
    ]
    cols = st.columns(4)
    for col, (name, description) in zip(cols, agents):
        with col:
            st.markdown(
                f'<div class="rp-agent"><strong>{name}</strong><span>{description}</span></div>',
                unsafe_allow_html=True,
            )
    st.caption("Workflow view: four configured agents. This is an architecture overview, not a live trace of each agent.")

def overview_page():
    hero()
    section("Executive overview" if not FR else "Vue exécutive",
            "A decision-support workspace for complex procurement documents." if not FR else "Un espace d'aide à la décision pour les appels d'offres complexes.")
    batch_id = st.session_state.get("latest_batch_id")
    batch_dir = OUTPUT_ROOT / batch_id if batch_id else None
    summary, reports = load_batch(batch_dir) if batch_dir else ({}, [])
    total = summary.get("total_documents", 0) or len(reports)
    completed = summary.get("completed", len(reports))
    failed = summary.get("failed", 0)
    pending = summary.get("pending", 0)
    average = summary.get("average_reviewer_score")
    cols = st.columns(4)
    with cols[0]: metric_card("Documents in latest batch", total)
    with cols[1]: metric_card("Completed", completed)
    with cols[2]: metric_card("Failed", failed)
    with cols[3]: metric_card("Average reviewer score", f"{average:.1f}/100" if isinstance(average, (int, float)) else "—")
    st.caption(f"Latest batch: `{batch_id or 'No batch run yet'}` · Pending: {pending}")
    section("The four-agent intelligence pipeline" if not FR else "Pipeline d'intelligence à quatre agents")
    show_agent_architecture()
    section("Latest batch snapshot" if not FR else "Aperçu du dernier lot")
    if summary:
        st.json(summary, expanded=False)
    elif not reports:
        st.info("No analysis has been run in this session yet. Open RFP Workspace to upload your first documents." if not FR else "Aucune analyse dans cette session. Ouvrez Espace RFP pour téléverser vos premiers documents.")
    if reports:
        rows = build_portfolio_rows(summary, reports)
        if rows:
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)



def preliminary_upload_assessment(upload):
    """Fast local upload pre-screen; full AI analysis remains separate."""
    import re
    import time

    started = time.perf_counter()
    raw = upload.getvalue()
    suffix = Path(upload.name).suffix.lower()
    warnings = []
    findings = []
    signals = {
        "requirements": 0,
        "deadlines": 0,
        "security_privacy": 0,
        "evaluation_criteria": 0,
    }
    readable = False
    pages = None
    characters = 0

    if not raw:
        warnings.append("The uploaded file is empty.")

    elif suffix == ".txt":
        sample = raw[:262144]
        text = sample.decode("utf-8-sig", errors="replace")
        text = re.sub(r"\s+", " ", text).strip()
        readable = bool(text)
        characters = len(text)

        patterns = {
            "requirements": r"requirement|deliverable|functionality|shall|must",
            "deadlines": r"deadline|due date|submission date|timeline",
            "security_privacy": r"security|privacy|PIPEDA|GDPR|encryption|compliance",
            "evaluation_criteria": r"evaluation criteria|scoring|weighting|award",
        }
        for key, pattern in patterns.items():
            signals[key] = len(re.findall(pattern, text, flags=re.IGNORECASE))

        if len(raw) > len(sample):
            warnings.append("Initial screening used the first 256 KB only.")

        findings.append("TXT file received and text sample screened.")

    elif suffix == ".pdf":
        readable = raw.startswith(b"%PDF-")
        if readable:
            findings.append("PDF signature detected; upload received successfully.")
            warnings.append(
                "For faster feedback, PDF page extraction is deferred to full analysis."
            )
        else:
            warnings.append("The file does not have a recognizable PDF signature.")

    else:
        warnings.append("Only PDF and TXT files are supported.")

    if readable and suffix == ".txt" and not any(signals.values()):
        warnings.append("No common RFP signals were detected in the initial text sample.")

    elapsed = round(time.perf_counter() - started, 3)

    from src.assessment_contract import PreliminaryAssessment

    assessment = {
        "filename": upload.name,
        "file_type": suffix.lstrip(".").upper(),
        "readable": readable,
        "pages": pages,
        "pages_checked": pages if pages is not None else "Deferred to full analysis",
        "characters": characters,
        "characters_checked": characters,
        "signals": signals,
        "requirements_signals": signals["requirements"],
        "deadline_signals": signals["deadlines"],
        "security_signals": signals["security_privacy"],
        "evaluation_signals": signals["evaluation_criteria"],
        "findings": findings,
        "warnings": warnings,
        "elapsed_seconds": elapsed,
        "status": "ready" if readable else "needs_review",
    }

    return PreliminaryAssessment.model_validate(assessment).model_dump()

def workspace_page():
    hero()
    section(T["workspace_fr"] if FR else T["workspace"])
    st.markdown(
        '<div class="rp-card"><h3>Secure, controlled document workflow</h3>'
        '<p>Upload PDF or TXT RFP files. Each document is processed independently '
        'and receives its own output directory. A failed document should not '
        'prevent other documents from completing.</p></div>',
        unsafe_allow_html=True,
    )

    uploads = st.file_uploader(
        T["upload_fr"] if FR else T["upload"],
        type=["pdf", "txt"],
        accept_multiple_files=True,
        help="PDF and TXT · 20 MB maximum per file",
        key="rfpilot_uploads",
    )

    valid = []
    invalid = []
    for upload in uploads or []:
        if upload.size > MAX_BYTES:
            invalid.append(f"{upload.name}: exceeds 20 MB")
        elif Path(upload.name).suffix.lower() not in (".pdf", ".txt"):
            invalid.append(f"{upload.name}: unsupported file type")
        else:
            valid.append(upload)

    if valid:
        st.success(
            f"{len(valid)} document(s) received. Preliminary feedback is "
            "generated locally before the full AI analysis."
        )

        st.dataframe(
            pd.DataFrame([
                {
                    "Document": f.name,
                    "Type": Path(f.name).suffix.upper(),
                    "Size": f"{f.size / 1024:.1f} KB",
                }
                for f in valid
            ]),
            use_container_width=True,
            hide_index=True,
        )

        st.markdown("### Instant preliminary feedback")
        st.caption(
            "This is a rapid preliminary screening, not the full AI reviewer "
            "assessment. TXT files are screened for common RFP signals. PDF "
            "screening checks the file signature only; text extraction is "
            "deferred to the full analysis."
        )

        if "rfpilot_preliminary_cache" not in st.session_state:
            st.session_state["rfpilot_preliminary_cache"] = {}

        cache = st.session_state["rfpilot_preliminary_cache"]

        for upload in valid:
            raw = upload.getvalue()
            digest = hashlib.sha256(raw).hexdigest()
            from src.assessment_contract import PreliminaryAssessment

            cached_assessment = cache.get(digest)
            try:
                if cached_assessment is None:
                    raise ValueError("No cached assessment")

                assessment = (
                    PreliminaryAssessment
                    .model_validate(cached_assessment)
                    .model_dump()
                )
                cache[digest] = assessment

            except Exception:
                with st.spinner(f"Refreshing assessment for {upload.name}..."):
                    assessment = preliminary_upload_assessment(upload)
                    cache[digest] = assessment
            with st.expander(
                f"{'✓' if assessment['readable'] else '⚠'} "
                f"{upload.name} — Preliminary assessment",
                expanded=True,
            ):
                cols = st.columns(4)
                cols[0].metric("Format recognized", "Yes" if assessment.get("readable", 0) else "No")
                cols[1].metric("Pages in file", assessment.get("pages_checked", 0))
                cols[2].metric("Characters checked", f"{assessment['characters_checked']:,}")
                cols[3].metric("Screening time", f"{assessment['elapsed_seconds'] or 0:.2f}s")

                signal_cols = st.columns(4)
                signal_cols[0].metric("Requirement signals", assessment.get("requirements_signals", 0))
                signal_cols[1].metric("Deadline signals", assessment.get("deadline_signals", 0))
                signal_cols[2].metric("Security signals", assessment.get("security_signals", 0))
                signal_cols[3].metric("Evaluation signals", assessment.get("evaluation_signals", 0))

                if assessment.get("findings", 0):
                    st.markdown("**Detected signals**")
                    for finding in assessment.get("findings", 0):
                        st.write(f"• {finding}")

                if assessment.get("warnings", 0):
                    st.markdown("**Items to review**")
                    for warning in assessment.get("warnings", 0):
                        st.warning(warning)

                if assessment.get("readable", 0):
                    st.info(
                        "Next: run the full multi-agent analysis to identify "
                        "individual requirements, architecture options, risks "
                        "and reviewer recommendations."
                    )

    for problem in invalid:
        st.warning(problem)

    run_label = T["run_fr"] if FR else T["run"]
    run = st.button(
        run_label,
        type="primary",
        disabled=not valid,
        use_container_width=True,
    )

    if run:
        batch_id = (
            datetime.now().strftime("%Y%m%d-%H%M%S")
            + "-" + uuid.uuid4().hex[:6]
        )
        batch_dir = OUTPUT_ROOT / batch_id
        input_dir = batch_dir / "inputs"
        input_dir.mkdir(parents=True, exist_ok=False)
        paths = []

        for index, upload in enumerate(valid, start=1):
            clean_name = Path(upload.name).name
            target = input_dir / f"{index:02d}_{clean_name}"
            target.write_bytes(upload.getvalue())
            paths.append(str(target))

        st.session_state["latest_batch_id"] = batch_id
        progress = st.progress(0, text="Preparing full AI analysis...")
        status_box = st.status("Running full RFP analysis...", expanded=True)
        status_text = st.empty()
        total = len(paths)
        count = {"value": 0}

        def progress_callback(*args, **kwargs):
            event = args[0] if args and isinstance(args[0], dict) else kwargs
            index = event.get("index", count["value"] + 1)
            filename = event.get("filename", "Document")
            state = event.get("state", "running")
            message = event.get("message", f"Processing {filename}")
            if state in ("completed", "failed"):
                count["value"] = max(count["value"], int(index))
            percent = min(99, int(count["value"] / max(total, 1) * 100))
            progress.progress(percent, text=str(message)[:180])
            status_text.caption(
                f"{state.upper()} · {filename} · {index}/{total}"
            )

        try:
            params = inspect.signature(run_multi_rfp).parameters
            if "progress_callback" in params:
                result = run_multi_rfp(
                    paths, str(batch_dir), progress_callback=progress_callback
                )
            else:
                result = run_multi_rfp(paths, str(batch_dir))

            progress.progress(100, text="Full analysis finished.")
            status_box.update(
                label="Full analysis finished",
                state="complete",
                expanded=False,
            )
            st.session_state["latest_batch_summary"] = result
            logger.info("Batch %s finished: %s", batch_id, result)
            st.success(f"Analysis run finished. Batch ID: {batch_id}")
            st.json(result, expanded=False)
            st.rerun()

        except Exception as exc:
            status_box.update(
                label="Batch processing encountered an error",
                state="error",
                expanded=True,
            )
            logger.exception("Batch %s failed", batch_id)
            st.error(f"Analysis failed: {exc}")
            st.exception(exc)
            st.info(
                "Any reports already written to this batch directory have "
                "been preserved."
            )

    elif not valid:
        st.info(T["empty_fr"] if FR else T["empty"])

def portfolio_page():
    hero()
    section("RFP portfolio comparison" if not FR else "Comparaison du portefeuille RFP")
    batch_id = st.session_state.get("latest_batch_id")
    if not batch_id:
        st.info("Run an analysis in RFP Workspace to populate the portfolio." if not FR else "Lancez une analyse dans Espace RFP pour alimenter le portefeuille.")
        return
    batch_dir = OUTPUT_ROOT / batch_id
    summary, reports = load_batch(batch_dir)
    rows = build_portfolio_rows(summary, reports)
    if rows:
        df = pd.DataFrame(rows)
        st.dataframe(df, use_container_width=True, hide_index=True)
        numeric = pd.to_numeric(df["Reviewer score"], errors="coerce").dropna()
        if not numeric.empty:
            st.bar_chart(pd.DataFrame({"Reviewer score": numeric.values}, index=df.loc[numeric.index, "RFP"].astype(str)))
    else:
        st.warning("No document-level results found yet.")
    st.caption(f"Batch folder: {batch_dir}")

def agent_page():
    hero()
    section("Agent intelligence & architecture" if not FR else "Intelligence et architecture des agents")
    show_agent_architecture()
    st.divider()
    st.markdown("**Execution model**")
    st.write("Documents → text extraction → requirements analysis → solution architecture → risk analysis → critic/reviewer → structured outputs.")
    st.markdown("**Model runtime**")
    st.write("Configured local Ollama runtime. The dashboard does not claim that a cloud model or external API is being used.")
    st.markdown("**Evaluation distinction**")
    st.write("Structural evaluation and AI reviewer assessment are separate signals. A high structural score does not automatically mean the proposed solution is correct or procurement-ready.")
    st.warning("Agent cards describe the configured workflow. Detailed per-agent timings and token counts are shown only if the underlying observability output actually contains them.")

def reports_page():
    hero()
    section(T["reports_fr"] if FR else T["reports"])
    batch_id = st.session_state.get("latest_batch_id")
    if not batch_id:
        st.info("Run an analysis first to view reports.")
        return
    batch_dir = OUTPUT_ROOT / batch_id
    summary, reports = load_batch(batch_dir)
    if not reports and not (batch_dir / "batch_summary.json").exists():
        st.info(T["no_reports_fr"] if FR else T["no_reports"])
        return
    st.download_button(
        "Download batch summary JSON",
        data=safe_json_bytes(summary),
        file_name=f"{batch_id}_batch_summary.json",
        mime="application/json",
        use_container_width=True,
    )
    for path, payload in reports:
        with st.expander(f"{path.parent.name} / {path.name}", expanded=False):
            st.json(payload, expanded=False)
            st.download_button(
                f"Download {path.name}",
                data=safe_json_bytes(payload),
                file_name=f"{path.parent.name}_{path.name}",
                mime="application/json",
                key=f"download_{path.as_posix()}",
            )
    rows = build_portfolio_rows(summary, reports)
    if rows:
        buffer = io.StringIO()
        writer = csv.DictWriter(buffer, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
        st.download_button(
            "Download portfolio CSV",
            data=buffer.getvalue().encode("utf-8"),
            file_name=f"{batch_id}_portfolio.csv",
            mime="text/csv",
            use_container_width=True,
        )

def system_page():
    hero()
    section("System status & project transparency" if not FR else "État du système et transparence")
    st.write("Project runtime: local Python virtual environment")
    st.write("Document formats: PDF and TXT")
    st.write("Maximum upload size: 20 MB per file")
    st.write("Batch mode: sequential processing with per-document output folders")
    st.write("Model provider: configured Ollama runtime")
    st.write("Application log: `logs/rfpilot_dashboard.log`")
    st.write("Batch outputs: `outputs/multi_rfp_batches/`")
    st.divider()
    st.markdown("**Known limitations**")
    st.write("- Scanned PDFs require OCR; OCR is not represented as implemented.")
    st.write("- Analysis quality depends on document quality, model output and reviewer validation.")
    st.write("- This is a decision-support prototype, not an automated procurement decision-maker.")
    st.write("- No security, privacy or regulatory certification is claimed by this interface.")
    st.divider()
    if st.button("Refresh application", use_container_width=True):
        st.rerun()



# ---------------------------------------------------------------------------
# MISSION CONTROL — persistent operational views over existing batch files
# ---------------------------------------------------------------------------

def get_batch_history():
    """Read persisted batch summaries; never infer a running process."""
    history = []

    if not OUTPUT_ROOT.exists():
        return history

    for folder in OUTPUT_ROOT.iterdir():
        if not folder.is_dir():
            continue

        summary_path = folder / "batch_summary.json"
        if not summary_path.is_file():
            continue

        summary = read_json(summary_path)
        if not isinstance(summary, dict) or not summary:
            continue

        history.append({
            "batch_id": folder.name,
            "path": folder,
            "summary": summary,
            "created_at": summary.get("created_at", ""),
            "mtime": folder.stat().st_mtime,
        })

    history.sort(
        key=lambda item: (
            str(item["created_at"]),
            item["mtime"],
        ),
        reverse=True,
    )
    return history


def get_analysis_payloads(batch_dir):
    """Load only persisted analysis.json documents for a batch."""
    payloads = []

    if not batch_dir.exists():
        return payloads

    for path in sorted(batch_dir.rglob("analysis.json")):
        if not path.is_file():
            continue

        payload = read_json(path)
        if isinstance(payload, dict) and payload:
            payloads.append((path, payload))

    return payloads


def safe_number(value):
    try:
        number = float(value)
        return number if number >= 0 else None
    except (TypeError, ValueError):
        return None


def batch_selector(history, key):
    if not history:
        st.info("No persisted batch history is available yet.")
        return None

    ids = [item["batch_id"] for item in history]
    by_id = {item["batch_id"]: item for item in history}

    selected = st.selectbox(
        "Select a batch",
        ids,
        index=0,
        key=key,
        format_func=lambda batch_id: (
            f"{batch_id} · "
            f"{display_status(by_id[batch_id]['summary'].get('status'))}"
        ),
    )
    return by_id[selected]


def mission_control_page():
    hero()
    section("Mission Control — operational overview")

    history = get_batch_history()

    if not history:
        st.info(
            "No saved batch summaries found. Upload an RFP in RFP Workspace "
            "to create the first run."
        )
        return

    total_batches = len(history)
    total_documents = 0
    completed_documents = 0
    failed_documents = 0
    pending_documents = 0
    reviewer_scores = []
    total_llm_calls = 0
    total_latency_ms = 0.0
    total_tokens = 0

    for item in history:
        summary = item["summary"]
        total_documents += int(summary.get("total_documents") or 0)
        completed_documents += int(summary.get("completed") or 0)
        failed_documents += int(summary.get("failed") or 0)
        pending_documents += int(summary.get("pending") or 0)

        results = summary.get("results", [])
        if isinstance(results, list):
            for result in results:
                if not isinstance(result, dict):
                    continue

                score = safe_number(result.get("reviewer_score"))
                if score is not None and score <= 100:
                    reviewer_scores.append(score)

                calls = safe_number(result.get("llm_calls"))
                latency = safe_number(result.get("latency_ms"))

                if calls is not None:
                    total_llm_calls += calls
                if latency is not None:
                    total_latency_ms += latency

        for _, analysis in get_analysis_payloads(item["path"]):
            obs = as_dict(analysis.get("observability"))
            tokens = safe_number(obs.get("total_tokens"))
            if tokens is not None:
                total_tokens += tokens

    average_score = (
        sum(reviewer_scores) / len(reviewer_scores)
        if reviewer_scores else None
    )

    st.caption(
        "Persistent metrics are calculated from saved batch summaries and "
        "analysis files. They do not represent a live process monitor."
    )

    cols = st.columns(4)
    cols[0].metric("Saved batches", total_batches)
    cols[1].metric("Documents processed", total_documents)
    cols[2].metric("Completed documents", completed_documents)
    cols[3].metric("Failed documents", failed_documents)

    cols = st.columns(4)
    cols[0].metric(
        "Pending documents",
        pending_documents,
    )
    cols[1].metric(
        "Average AI reviewer score",
        f"{average_score:.1f}/100" if average_score is not None else "N/A",
    )
    cols[2].metric("Recorded LLM calls", int(total_llm_calls))
    cols[3].metric(
        "Recorded tokens",
        f"{int(total_tokens):,}" if total_tokens else "N/A",
    )

    latest = history[0]
    latest_summary = latest["summary"]

    st.markdown("### Latest saved run")
    latest_cols = st.columns(3)
    latest_cols[0].metric(
        "Batch status",
        display_status(latest_summary.get("status")),
    )
    latest_cols[1].metric(
        "Documents in batch",
        latest_summary.get("total_documents", 0),
    )
    latest_cols[2].metric(
        "Average reviewer score",
        (
            f"{safe_number(latest_summary.get('average_reviewer_score')):.1f}/100"
            if safe_number(latest_summary.get("average_reviewer_score")) is not None
            else "N/A"
        ),
    )

    st.code(latest["batch_id"])

    st.markdown("### Historical batch activity")
    rows = []

    for item in history:
        summary = item["summary"]
        rows.append({
            "Batch ID": item["batch_id"],
            "Created": item["created_at"] or "Unknown",
            "Status": display_status(summary.get("status")),
            "Documents": summary.get("total_documents", 0),
            "Completed": summary.get("completed", 0),
            "Failed": summary.get("failed", 0),
            "Pending": summary.get("pending", 0),
            "AI reviewer score": summary.get("average_reviewer_score"),
        })

    st.dataframe(
        pd.DataFrame(rows),
        use_container_width=True,
        hide_index=True,
    )

    st.markdown("### Recorded execution volume")
    volume = pd.DataFrame([
        {"Metric": "LLM calls", "Value": int(total_llm_calls)},
        {"Metric": "Workflow latency (minutes)", "Value": round(total_latency_ms / 60000, 2)},
        {"Metric": "Tokens with available metadata", "Value": int(total_tokens)},
    ])
    st.dataframe(volume, use_container_width=True, hide_index=True)


def portfolio_page():
    hero()
    section("RFP portfolio — historical comparison")

    history = get_batch_history()
    selected = batch_selector(history, "mission_portfolio_batch")

    if selected is None:
        return

    summary, reports = load_batch(selected["path"])
    rows = build_portfolio_rows(summary, reports)

    if rows:
        df = pd.DataFrame(rows)
        st.dataframe(df, use_container_width=True, hide_index=True)

        numeric = pd.to_numeric(
            df["Reviewer score"], errors="coerce"
        ).dropna()

        if not numeric.empty:
            chart_df = pd.DataFrame({
                "Reviewer score": numeric.values,
            }, index=df.loc[numeric.index, "RFP"].astype(str))
            st.markdown("### Reviewer score by document")
            st.bar_chart(chart_df)

    else:
        st.warning("No document-level results were found for this batch.")

    st.caption(f"Batch folder: {selected['path']}")


def evaluation_page():
    hero()
    section("Evaluation — quality and consistency evidence")

    st.info(
        "The deterministic structural score and AI reviewer score are "
        "different measurements. Neither is presented as a human-certified "
        "procurement decision."
    )

    history = get_batch_history()
    selected = batch_selector(history, "mission_evaluation_batch")

    if selected is None:
        return

    analyses = get_analysis_payloads(selected["path"])

    if not analyses:
        st.warning("No analysis.json files were found for this batch.")
        return

    for path, payload in analyses:
        document = as_dict(payload.get("document"))
        evaluation = as_dict(payload.get("evaluation"))
        review = as_dict(payload.get("review"))

        filename = document.get("filename", path.parent.name)

        with st.expander(filename, expanded=True):
            structural_score = safe_number(
                evaluation.get("score_percent")
            )
            reviewer_score = safe_number(review.get("score"))

            cols = st.columns(4)
            cols[0].metric(
                "Structural score",
                f"{structural_score:.1f}%"
                if structural_score is not None else "N/A",
            )
            cols[1].metric(
                "AI reviewer score",
                f"{reviewer_score:.0f}/100"
                if reviewer_score is not None else "N/A",
            )
            cols[2].metric(
                "Checks passed",
                evaluation.get("passed_checks", "N/A"),
            )
            cols[3].metric(
                "Applicable checks",
                evaluation.get("total_applicable_checks", "N/A"),
            )

            st.caption(
                evaluation.get(
                    "evaluation_type",
                    "Evaluation type not specified in saved data.",
                )
            )

            checks = evaluation.get("checks", [])
            if isinstance(checks, list) and checks:
                check_rows = []
                for check in checks:
                    if not isinstance(check, dict):
                        continue

                    passed = check.get("passed")
                    status = (
                        "Passed" if passed is True
                        else "Failed" if passed is False
                        else "Not applicable"
                    )

                    check_rows.append({
                        "Check": check.get("name", "Unnamed check"),
                        "Status": status,
                        "Applicable": check.get("applicable"),
                        "Details": check.get("detail", ""),
                    })

                if check_rows:
                    st.dataframe(
                        pd.DataFrame(check_rows),
                        use_container_width=True,
                        hide_index=True,
                    )

            if review.get("issues"):
                st.markdown("**AI reviewer findings**")
                st.json(review["issues"], expanded=False)

            if review.get("recommendations"):
                st.markdown("**AI reviewer recommendations**")
                st.json(review["recommendations"], expanded=False)

            if evaluation.get("limitations"):
                st.caption(evaluation["limitations"])


def observability_page():
    hero()
    section("Observability — model execution and resource metrics")

    st.caption(
        "These are persisted measurements from completed or partially "
        "completed analyses. Local API cost excludes hardware and electricity."
    )

    history = get_batch_history()
    selected = batch_selector(history, "mission_observability_batch")

    if selected is None:
        return

    analyses = get_analysis_payloads(selected["path"])

    if not analyses:
        st.warning("No analysis files are available for this batch.")
        return

    rows = []
    call_rows = []

    for path, payload in analyses:
        document = as_dict(payload.get("document"))
        obs = as_dict(payload.get("observability"))
        filename = document.get("filename", path.parent.name)

        rows.append({
            "Document": filename,
            "Provider": obs.get("provider", "Not recorded"),
            "Model": obs.get("model", "Not recorded"),
            "LLM calls": obs.get("llm_call_count"),
            "Successful": obs.get("successful_llm_calls"),
            "Failed": obs.get("failed_llm_calls"),
            "Workflow seconds": (
                round(safe_number(obs.get("total_workflow_latency_ms")) / 1000, 2)
                if safe_number(obs.get("total_workflow_latency_ms")) is not None
                else None
            ),
            "Input tokens": obs.get("input_tokens"),
            "Output tokens": obs.get("output_tokens"),
            "Total tokens": obs.get("total_tokens"),
            "Local API cost USD": obs.get("local_api_cost_usd"),
        })

        individual_calls = obs.get("individual_calls", [])
        if isinstance(individual_calls, list):
            for index, call in enumerate(individual_calls, start=1):
                if not isinstance(call, dict):
                    continue
                call_rows.append({
                    "Document": filename,
                    "Call": index,
                    "Model": call.get("model"),
                    "Latency ms": call.get("latency_ms"),
                    "Success": call.get("success"),
                    "Input tokens": call.get("input_tokens"),
                    "Output tokens": call.get("output_tokens"),
                })

    st.markdown("### Per-document execution")
    st.dataframe(
        pd.DataFrame(rows),
        use_container_width=True,
        hide_index=True,
    )

    total_calls = sum(
        int(row["LLM calls"] or 0)
        for row in rows
        if isinstance(row["LLM calls"], (int, float))
    )
    successful_calls = sum(
        int(row["Successful"] or 0)
        for row in rows
        if isinstance(row["Successful"], (int, float))
    )
    failed_calls = sum(
        int(row["Failed"] or 0)
        for row in rows
        if isinstance(row["Failed"], (int, float))
    )

    cols = st.columns(3)
    cols[0].metric("LLM calls", total_calls)
    cols[1].metric("Successful calls", successful_calls)
    cols[2].metric("Failed calls", failed_calls)

    if call_rows:
        st.markdown("### Individual model calls")
        st.dataframe(
            pd.DataFrame(call_rows),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.warning(
            "Individual call details were not persisted for this batch."
        )

    st.markdown("### Cost and measurement notes")
    st.write(
        "Local Ollama inference has no per-token API charge. "
        "Electricity, hardware depreciation and local infrastructure costs "
        "are not included."
    )
    st.write(
        "Token totals are only meaningful where the model runtime supplied "
        "token usage metadata. Missing values are not treated as zero."
    )


def reports_page():
    hero()
    section("Audit & Reports — persisted artifacts")

    history = get_batch_history()
    selected = batch_selector(history, "mission_reports_batch")

    if selected is None:
        return

    batch_id = selected["batch_id"]
    batch_dir = selected["path"]
    summary, reports = load_batch(batch_dir)

    if not summary and not reports:
        st.info("No reports are available for this batch.")
        return

    st.markdown("### Batch summary")
    st.download_button(
        "Download batch summary JSON",
        data=safe_json_bytes(summary),
        file_name=f"{batch_id}_batch_summary.json",
        mime="application/json",
        use_container_width=True,
    )

    for path, payload in reports:
        with st.expander(
            f"{path.parent.name} / {path.name}",
            expanded=False,
        ):
            st.json(payload, expanded=False)
            st.download_button(
                f"Download {path.name}",
                data=safe_json_bytes(payload),
                file_name=f"{path.parent.name}_{path.name}",
                mime="application/json",
                key=f"download_{batch_id}_{path.as_posix()}",
            )

    rows = build_portfolio_rows(summary, reports)
    if rows:
        buffer = io.StringIO()
        writer = csv.DictWriter(
            buffer,
            fieldnames=list(rows[0].keys()),
        )
        writer.writeheader()
        writer.writerows(rows)

        st.download_button(
            "Download portfolio CSV",
            data=buffer.getvalue().encode("utf-8"),
            file_name=f"{batch_id}_portfolio.csv",
            mime="text/csv",
            use_container_width=True,
        )

    st.caption(f"Persisted batch directory: {batch_dir}")


with st.sidebar:
    st.markdown(
        '<div style="padding:10px 4px 18px"><div style="font-size:2rem;font-weight:900;letter-spacing:-.06em;color:#fff">RP<span style="color:#FFE600">.</span></div><div style="font-size:.72rem;letter-spacing:.16em;color:#C4C4CD">RFPILOT AI</div></div>',
        unsafe_allow_html=True,
    )
    st.caption("INTELLIGENT RFP ANALYSIS")
    page = st.radio("NAVIGATION" if not FR else "NAVIGATION", NAV, label_visibility="collapsed")
    st.divider()
    st.markdown("**Runtime**")
    st.markdown('<span class="rp-chip">Local AI</span><span class="rp-chip">Multi-agent</span>', unsafe_allow_html=True)
    st.caption("Designed in Montréal · Canada")
    st.divider()
    if st.session_state.get("latest_batch_id"):
        st.caption("Active batch")
        st.code(st.session_state["latest_batch_id"])

if page == NAV[0]:
    mission_control_page()
elif page == NAV[1]:
    workspace_page()
elif page == NAV[2]:
    portfolio_page()
elif page == NAV[3]:
    agent_page()
elif page == NAV[4]:
    evaluation_page()
elif page == NAV[5]:
    observability_page()
elif page == NAV[6]:
    reports_page()
else:
    system_page()
