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
HISTORICAL_BATCH_REGISTRY = ROOT / "data" / "historical_batch_registry.json"
HISTORICAL_BATCH_ARTIFACTS = ROOT / "data" / "historical_batch_artifacts"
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

def ui(en: str, fr: str) -> str:
    """Return interface text in the selected language."""
    return fr if FR else en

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
        return ui("Available", "Disponible")
    status = str(value).replace("_", " ").title()
    translations = {
        "Ready": "Prêt",
        "Needs Review": "À vérifier",
        "Completed": "Terminé",
        "Complete": "Terminé",
        "Failed": "Échec",
        "Pending": "En attente",
        "Running": "En cours",
        "Processing": "En traitement",
        "Available": "Disponible",
        "Report Generated": "Rapport généré",
    }
    return translations.get(status, status) if FR else status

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
          <span class="rp-chip">{ui("Multi-agent AI", "IA multi-agents")}</span>
          <span class="rp-chip">{ui("Local Ollama inference", "Inférence locale avec Ollama")}</span>
          <span class="rp-chip">PDF + TXT</span>
          <span class="rp-chip">{ui("Batch analysis", "Analyse par lots")}</span>
          <span class="rp-chip">{ui("Evaluation & observability", "Évaluation et observabilité")}</span>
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
        (
            ui("01 · Requirements Analyst", "01 · Analyste des exigences"),
            ui(
                "Extracts functional and non-functional requirements, IDs and traceability.",
                "Extrait les exigences fonctionnelles et non fonctionnelles, leurs identifiants et leur traçabilité.",
            ),
        ),
        (
            ui("02 · Solution Architect", "02 · Architecte de solutions"),
            ui(
                "Transforms requirements into a structured solution architecture.",
                "Transforme les exigences en une architecture de solution structurée.",
            ),
        ),
        (
            ui("03 · Risk Analyst", "03 · Analyste des risques"),
            ui(
                "Identifies delivery, security, operational and implementation risks.",
                "Identifie les risques liés à la livraison, à la sécurité, aux opérations et à la mise en œuvre.",
            ),
        ),
        (
            ui("04 · Critic & Reviewer", "04 · Critique et réviseur"),
            ui(
                "Reviews completeness, consistency and areas requiring revision.",
                "Vérifie l’exhaustivité, la cohérence et les éléments nécessitant une révision.",
            ),
        ),
    ]
    cols = st.columns(4)
    for col, (name, description) in zip(cols, agents):
        with col:
            st.markdown(
                f'<div class="rp-agent"><strong>{name}</strong><span>{description}</span></div>',
                unsafe_allow_html=True,
            )
    st.caption(ui("Workflow view: four configured agents. This is an architecture overview, not a live trace of each agent.", "Vue du flux : quatre agents configurés. Il s’agit d’un aperçu de l’architecture, et non d’une trace en direct de chaque agent."))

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
    st.caption(fui("Latest batch", "Dernier lot") + f": `{batch_id or ('Aucun lot exécuté' if FR else 'No batch run yet')}` · " + ui("Pending", "En attente") + f": {pending}")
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
        f'<div class="rp-card"><h3>{ui("Secure, controlled document workflow", "Flux documentaire sécurisé et contrôlé")}</h3>'
        f'<p>{ui("Upload PDF or TXT RFP files. Each document is processed independently and receives its own output directory. A failed document should not prevent other documents from completing.", "Téléversez des appels d’offres au format PDF ou TXT. Chaque document est traité indépendamment et reçoit son propre dossier de sortie. L’échec d’un document ne devrait pas empêcher le traitement des autres.")}</p></div>',
        unsafe_allow_html=True,
    )

    uploads = st.file_uploader(
        T["upload_fr"] if FR else T["upload"],
        type=["pdf", "txt"],
        accept_multiple_files=True,
        help=ui("PDF and TXT · 20 MB maximum per file", "PDF et TXT · 20 Mo maximum par fichier"),
        key="rfpilot_uploads",
    )

    valid = []
    invalid = []
    for upload in uploads or []:
        if upload.size > MAX_BYTES:
            invalid.append(
                f"{upload.name}: {ui('exceeds 20 MB', 'dépasse 20 Mo')}"
            )
        elif Path(upload.name).suffix.lower() not in (".pdf", ".txt"):
            invalid.append(
                f"{upload.name}: {ui('unsupported file type', 'type de fichier non pris en charge')}"
            )
        else:
            valid.append(upload)

    if valid:
        st.success(
            ui(
                f"{len(valid)} document(s) received. Preliminary feedback is generated locally before the full AI analysis.",
                f"{len(valid)} document(s) reçu(s). Une évaluation préliminaire est générée localement avant l’analyse complète par IA.",
            )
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

        st.markdown(ui("### Instant preliminary feedback", "### Évaluation préliminaire instantanée"))
        st.caption(
            ui(
                "This is a rapid preliminary screening, not the full AI reviewer assessment. TXT files are screened for common RFP signals. PDF screening checks the file signature only; text extraction is deferred to the full analysis.",
                "Il s’agit d’un examen préliminaire rapide, et non de l’évaluation complète du réviseur IA. Les fichiers TXT sont vérifiés pour repérer des indices courants d’appel d’offres. Pour les PDF, seul le début du fichier est vérifié; l’extraction du texte est reportée à l’analyse complète.",
            )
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
                with st.spinner(
                    ui(
                        f"Refreshing assessment for {upload.name}...",
                        f"Actualisation de l’évaluation de {upload.name}...",
                    )
                ):
                    assessment = preliminary_upload_assessment(upload)
                    cache[digest] = assessment
            with st.expander(
                f"{'✓' if assessment['readable'] else '⚠'} "
                f"{upload.name} — {ui('Preliminary assessment', 'Évaluation préliminaire')}",
                expanded=True,
            ):
                cols = st.columns(4)
                cols[0].metric(ui("Format recognized", "Format reconnu"), ui("Yes", "Oui") if assessment.get("readable", 0) else ui("No", "Non"))
                cols[1].metric(ui("Pages in file", "Pages dans le fichier"), assessment.get("pages_checked", 0))
                cols[2].metric(ui("Characters checked", "Caractères vérifiés"), f"{assessment['characters_checked']:,}")
                cols[3].metric(ui("Screening time", "Durée de l’examen"), f"{assessment['elapsed_seconds'] or 0:.2f}s")

                signal_cols = st.columns(4)
                signal_cols[0].metric(ui("Requirement signals", "Indices d’exigences"), assessment.get("requirements_signals", 0))
                signal_cols[1].metric(ui("Deadline signals", "Indices d’échéances"), assessment.get("deadline_signals", 0))
                signal_cols[2].metric(ui("Security signals", "Indices de sécurité"), assessment.get("security_signals", 0))
                signal_cols[3].metric(ui("Evaluation signals", "Indices d’évaluation"), assessment.get("evaluation_signals", 0))

                if assessment.get("findings", 0):
                    st.markdown(ui("**Detected signals**", "**Indices détectés**"))
                    for finding in assessment.get("findings", 0):
                        st.write(f"• {finding}")

                if assessment.get("warnings", 0):
                    st.markdown(ui("**Items to review**", "**Éléments à vérifier**"))
                    for warning in assessment.get("warnings", 0):
                        st.warning(warning)

                if assessment.get("readable", 0):
                    st.info(
                        ui(
                            "Next: run the full multi-agent analysis to identify individual requirements, architecture options, risks and reviewer recommendations.",
                            "Étape suivante : lancez l’analyse complète multi-agents pour identifier les exigences individuelles, les options d’architecture, les risques et les recommandations du réviseur.",
                        )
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
        progress = st.progress(0, text=ui("Preparing full AI analysis...", "Préparation de l’analyse complète par IA..."))
        status_box = st.status(ui("Running full RFP analysis...", "Analyse complète de l’appel d’offres en cours..."), expanded=True)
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

            progress.progress(100, text=ui("Full analysis finished.", "Analyse complète terminée."))
            status_box.update(
                label=ui("Full analysis finished", "Analyse complète terminée"),
                state="complete",
                expanded=False,
            )
            st.session_state["latest_batch_summary"] = result
            logger.info("Batch %s finished: %s", batch_id, result)
            st.success(f"{ui('Analysis run finished. Batch ID', 'Analyse terminée. Identifiant du lot')}: {batch_id}")
            st.json(result, expanded=False)
            st.rerun()

        except Exception as exc:
            status_box.update(
                label=ui("Batch processing encountered an error", "Une erreur est survenue pendant le traitement du lot"),
                state="error",
                expanded=True,
            )
            logger.exception("Batch %s failed", batch_id)
            st.error(f"{ui('Analysis failed', 'Échec de l’analyse')}: {exc}")
            st.exception(exc)
            st.info(
                ui(
                    "Any reports already written to this batch directory have been preserved.",
                    "Les rapports déjà enregistrés dans le dossier de ce lot ont été conservés.",
                )
            )

    elif not valid:
        st.info(T["empty_fr"] if FR else T["empty"])

def portfolio_page():
    hero()
    section(ui("RFP portfolio comparison", "Comparaison du portefeuille RFP"))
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
        st.warning(ui("No document-level results found yet.", "Aucun résultat par document n’a encore été trouvé."))
    st.caption(f"{ui('Batch folder', 'Dossier du lot')}: {batch_dir}")

def agent_page():
    hero()
    section("Agent intelligence & architecture" if not FR else "Intelligence et architecture des agents")
    show_agent_architecture()
    st.divider()
    st.markdown(ui("**Execution model**", "**Modèle d’exécution**"))
    st.write(ui("Documents → text extraction → requirements analysis → solution architecture → risk analysis → critic/reviewer → structured outputs.", "Documents → extraction du texte → analyse des exigences → architecture de solution → analyse des risques → critique et révision → résultats structurés."))
    st.markdown(ui("**Model runtime**", "**Environnement d’exécution du modèle**"))
    st.write(ui("Configured local Ollama runtime. The dashboard does not claim that a cloud model or external API is being used.", "Environnement Ollama local configuré. Le tableau de bord ne prétend pas utiliser un modèle infonuagique ni une API externe."))
    st.markdown(ui("**Evaluation distinction**", "**Distinction entre les évaluations**"))
    st.write(ui("Structural evaluation and AI reviewer assessment are separate signals. A high structural score does not automatically mean the proposed solution is correct or procurement-ready.", "L’évaluation structurelle et celle du réviseur IA sont deux indicateurs distincts. Un score structurel élevé ne signifie pas automatiquement que la solution proposée est correcte ou prête pour l’approvisionnement."))
    st.warning(ui("Agent cards describe the configured workflow. Detailed per-agent timings and token counts are shown only if the underlying observability output actually contains them.", "Les fiches des agents décrivent le flux configuré. Les durées et le nombre de jetons par agent ne sont affichés que si les données d’observabilité les contiennent réellement."))

def reports_page():
    hero()
    section(T["reports_fr"] if FR else T["reports"])
    batch_id = st.session_state.get("latest_batch_id")
    if not batch_id:
        st.info(ui("Run an analysis first to view reports.", "Lancez d’abord une analyse pour consulter les rapports."))
        return
    batch_dir = OUTPUT_ROOT / batch_id
    summary, reports = load_batch(batch_dir)
    if not reports and not (batch_dir / "batch_summary.json").exists():
        st.info(T["no_reports_fr"] if FR else T["no_reports"])
        return
    st.download_button(
        ui("Download batch summary JSON", "Télécharger le résumé JSON du lot"),
        data=safe_json_bytes(summary),
        file_name=f"{batch_id}_batch_summary.json",
        mime="application/json",
        use_container_width=True,
    )
    for path, payload in reports:
        with st.expander(f"{path.parent.name} / {path.name}", expanded=False):
            st.json(payload, expanded=False)
            st.download_button(
                f"{ui('Download', 'Télécharger')} {path.name}",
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
            ui("Download portfolio CSV", "Télécharger le portefeuille au format CSV"),
            data=buffer.getvalue().encode("utf-8"),
            file_name=f"{batch_id}_portfolio.csv",
            mime="text/csv",
            use_container_width=True,
        )

def system_page():
    hero()
    section(ui("System status & project transparency", "État du système et transparence du projet") if not FR else "État du système et transparence")
    st.write(ui("Project runtime: local Python virtual environment", "Environnement du projet : environnement virtuel Python local"))
    st.write(ui("Document formats: PDF and TXT", "Formats des documents : PDF et TXT"))
    st.write(ui("Maximum upload size: 20 MB per file", "Taille maximale : 20 Mo par fichier"))
    st.write(ui("Batch mode: sequential processing with per-document output folders", "Mode par lot : traitement séquentiel avec un dossier de sortie par document"))
    st.write(ui("Model provider: configured Ollama runtime", "Fournisseur du modèle : environnement Ollama configuré"))
    st.write(ui("Application log:", "Journal de l’application :") + " `logs/rfpilot_dashboard.log`")
    st.write(ui("Batch outputs:", "Résultats des lots :") + " `outputs/multi_rfp_batches/`")
    st.divider()
    st.markdown(ui("**Known limitations**", "**Limites connues**"))
    st.write(ui("- Scanned PDFs require OCR; OCR is not represented as implemented.", "- Les PDF numérisés nécessitent la reconnaissance optique de caractères (OCR), qui n’est pas présentée comme implémentée."))
    st.write(ui("- Analysis quality depends on document quality, model output and reviewer validation.", "- La qualité de l’analyse dépend du document, des résultats du modèle et de la validation du réviseur."))
    st.write(ui("- This is a decision-support prototype, not an automated procurement decision-maker.", "- Il s’agit d’un prototype d’aide à la décision, et non d’un système automatisant les décisions d’approvisionnement."))
    st.write(ui("- No security, privacy or regulatory certification is claimed by this interface.", "- Cette interface ne revendique aucune certification de sécurité, de confidentialité ou de conformité réglementaire."))
    st.divider()
    if st.button(ui("Refresh application", "Actualiser l’application"), use_container_width=True):
        st.cache_data.clear()
        st.session_state["_manual_refresh_notice"] = True
        st.rerun()

    if st.session_state.pop("_manual_refresh_notice", False):
        st.success(ui(
            "Application refreshed successfully.",
            "Application actualisée avec succès."
        ))



# ---------------------------------------------------------------------------
# MISSION CONTROL — persistent operational views over existing batch files
# ---------------------------------------------------------------------------

def get_batch_history():
    """Read local batches and the single tracked historical cloud record."""
    history = []
    by_id = {}

    if OUTPUT_ROOT.exists():
        for folder in OUTPUT_ROOT.iterdir():
            if not folder.is_dir():
                continue

            summary_path = folder / "batch_summary.json"
            if not summary_path.is_file():
                continue

            summary = read_json(summary_path)
            if not isinstance(summary, dict) or not summary:
                continue

            item = {
                "batch_id": folder.name,
                "path": folder,
                "summary": summary,
                "created_at": summary.get("created_at", ""),
                "mtime": folder.stat().st_mtime,
            }
            history.append(item)
            by_id[folder.name] = item

    registry = read_json(HISTORICAL_BATCH_REGISTRY)
    records = registry.get("batches", []) if isinstance(registry, dict) else []

    if isinstance(records, list):
        for record in records:
            if not isinstance(record, dict):
                continue

            batch_id = record.get("batch_id")
            summary = record.get("summary")

            if not isinstance(batch_id, str) or not isinstance(summary, dict):
                continue

            if batch_id in by_id:
                by_id[batch_id]["summary"].update({
                    key: summary[key]
                    for key in ("policy_approval", "policy_threshold", "policy_note")
                    if key in summary
                })
                continue

            item = {
                "batch_id": batch_id,
                "path": HISTORICAL_BATCH_ARTIFACTS / batch_id,
                "summary": summary,
                "created_at": record.get("created_at", summary.get("created_at", "")),
                "mtime": 0,
            }
            history.append(item)
            by_id[batch_id] = item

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
        st.info(ui("No persisted batch history is available yet.", "Aucun historique de lots enregistré n’est disponible pour le moment."))
        return None

    ids = [item["batch_id"] for item in history]
    by_id = {item["batch_id"]: item for item in history}

    selected = st.selectbox(
        ui("Select a batch", "Sélectionner un lot"),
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
    section(ui("Mission Control — operational overview", "Centre de contrôle — aperçu opérationnel"))

    history = get_batch_history()

    if not history:
        st.info(
            ui(
                "No saved batch summaries found. Upload an RFP in RFP Workspace to create the first run.",
                "Aucun résumé de lot enregistré. Téléversez un appel d’offres dans l’espace RFP pour créer la première exécution.",
            )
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
        ui(
            "Persistent metrics are calculated from saved batch summaries and analysis files. They do not represent a live process monitor.",
            "Les mesures persistantes sont calculées à partir des résumés de lots et des fichiers d’analyse enregistrés. Elles ne constituent pas une surveillance des processus en temps réel.",
        )
    )

    cols = st.columns(4)
    cols[0].metric(ui("Saved batches", "Lots enregistrés"), total_batches)
    cols[1].metric(ui("Documents processed", "Documents traités"), total_documents)
    cols[2].metric(ui("Completed documents", "Documents terminés"), completed_documents)
    cols[3].metric(ui("Failed documents", "Documents en échec"), failed_documents)

    cols = st.columns(4)
    cols[0].metric(
        ui("Pending documents", "Documents en attente"),
        pending_documents,
    )
    cols[1].metric(
        ui("Average AI reviewer score", "Score moyen du réviseur IA"),
        f"{average_score:.1f}/100" if average_score is not None else "N/A",
    )
    cols[2].metric(ui("Recorded LLM calls", "Appels LLM enregistrés"), int(total_llm_calls))
    cols[3].metric(
        ui("Recorded tokens", "Jetons enregistrés"),
        f"{int(total_tokens):,}" if total_tokens else "N/A",
    )

    latest = history[0]
    latest_summary = latest["summary"]

    st.markdown(ui("### Latest saved run", "### Dernière exécution enregistrée"))
    latest_cols = st.columns(3)
    latest_cols[0].metric(
        ui("Batch status", "État du lot"),
        display_status(latest_summary.get("status")),
    )
    latest_cols[1].metric(
        ui("Documents in batch", "Documents dans le lot"),
        latest_summary.get("total_documents", 0),
    )
    latest_cols[2].metric(
        ui("Average reviewer score", "Score moyen du réviseur"),
        (
            f"{safe_number(latest_summary.get('average_reviewer_score')):.1f}/100"
            if safe_number(latest_summary.get("average_reviewer_score")) is not None
            else "N/A"
        ),
    )

    st.code(latest["batch_id"])

    st.markdown(ui("### Historical batch activity", "### Historique des lots"))
    rows = []

    for item in history:
        summary = item["summary"]
        rows.append({
            "Batch ID": item["batch_id"],
            "Created": item["created_at"] or ui("Unknown", "Inconnu"),
            "Status": display_status(summary.get("status")),
            "Documents": summary.get("total_documents", 0),
            "Completed": summary.get("completed", 0),
            "Failed": summary.get("failed", 0),
            "Pending": summary.get("pending", 0),
            "AI reviewer score": summary.get("average_reviewer_score"),
        })

    history_display = pd.DataFrame(rows).rename(columns={
        "Batch ID": ui("Batch ID", "Identifiant du lot"),
        "Created": ui("Created", "Créé le"),
        "Status": ui("Status", "État"),
        "Documents": ui("Documents", "Documents"),
        "Completed": ui("Completed", "Terminés"),
        "Failed": ui("Failed", "En échec"),
        "Pending": ui("Pending", "En attente"),
        "AI reviewer score": ui("AI reviewer score", "Score du réviseur IA"),
    })
    st.dataframe(
        history_display,
        use_container_width=True,
        hide_index=True,
    )

    st.markdown(ui("### Recorded execution volume", "### Volume d’exécution enregistré"))
    volume = pd.DataFrame([
        {"Metric": ui("LLM calls", "Appels LLM"), "Value": int(total_llm_calls)},
        {"Metric": ui("Workflow latency (minutes)", "Durée du flux de travail (minutes)"), "Value": round(total_latency_ms / 60000, 2)},
        {"Metric": ui("Tokens with available metadata", "Jetons avec métadonnées disponibles"), "Value": int(total_tokens)},
    ])
    st.dataframe(volume, use_container_width=True, hide_index=True)


def portfolio_page():
    hero()
    section(ui("RFP portfolio — historical comparison", "Portefeuille RFP — comparaison historique"))

    history = get_batch_history()
    selected = batch_selector(history, "mission_portfolio_batch")

    if selected is None:
        return

    summary, reports = load_batch(selected["path"])
    rows = build_portfolio_rows(summary, reports)

    if rows:
        df = pd.DataFrame(rows)
        display_df = df.rename(columns={
            "RFP": ui("RFP", "Appel d’offres"),
            "Status": ui("Status", "État"),
            "Reviewer score": ui("Reviewer score", "Score du réviseur"),
            "Details": ui("Details", "Détails"),
        })
        st.dataframe(display_df, use_container_width=True, hide_index=True)

        numeric = pd.to_numeric(
            df["Reviewer score"], errors="coerce"
        ).dropna()

        if not numeric.empty:
            chart_df = pd.DataFrame({
                "Reviewer score": numeric.values,
            }, index=df.loc[numeric.index, "RFP"].astype(str))
            st.markdown(ui("### Reviewer score by document", "### Score du réviseur par document"))
            st.bar_chart(chart_df)

    else:
        st.warning(ui("No document-level results were found for this batch.", "Aucun résultat par document n’a été trouvé pour ce lot."))

    st.caption(f"{ui('Batch folder', 'Dossier du lot')}: {selected['path']}")


def evaluation_page():
    hero()
    section(ui("Evaluation — quality and consistency evidence", "Évaluation — qualité et cohérence des résultats"))

    st.info(
        ui(
            "The deterministic structural score and AI reviewer score are different measurements. Neither is presented as a human-certified procurement decision.",
            "Le score structurel déterministe et le score du réviseur IA sont deux mesures différentes. Aucun des deux n’est présenté comme une décision d’approvisionnement certifiée par un humain.",
        )
    )

    history = get_batch_history()
    selected = batch_selector(history, "mission_evaluation_batch")

    if selected is None:
        return

    analyses = get_analysis_payloads(selected["path"])

    if not analyses:
        st.warning(ui("No analysis.json files were found for this batch.", "Aucun fichier analysis.json n’a été trouvé pour ce lot."))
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
                ui("Structural score", "Score structurel"),
                f"{structural_score:.1f}%"
                if structural_score is not None else "N/A",
            )
            cols[1].metric(
                ui("AI reviewer score", "Score du réviseur IA"),
                f"{reviewer_score:.0f}/100"
                if reviewer_score is not None else "N/A",
            )
            cols[2].metric(
                ui("Checks passed", "Vérifications réussies"),
                evaluation.get("passed_checks", "N/A"),
            )
            cols[3].metric(
                ui("Applicable checks", "Vérifications applicables"),
                evaluation.get("total_applicable_checks", "N/A"),
            )

            st.caption(
                evaluation.get(
                    "evaluation_type",
                    ui("Evaluation type not specified in saved data.", "Type d’évaluation non précisé dans les données enregistrées."),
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
                        ui("Passed", "Réussi") if passed is True
                        else ui("Failed", "Échec") if passed is False
                        else ui("Not applicable", "Non applicable")
                    )

                    check_rows.append({
                        ui("Check", "Vérification"): check.get("name", ui("Unnamed check", "Vérification sans nom")),
                        ui("Status", "État"): status,
                        ui("Applicable", "Applicable"): check.get("applicable"),
                        ui("Details", "Détails"): check.get("detail", ""),
                    })

                if check_rows:
                    st.dataframe(
                        pd.DataFrame(check_rows),
                        use_container_width=True,
                        hide_index=True,
                    )

            structured_findings = review.get("findings", [])
            if isinstance(structured_findings, list) and structured_findings:
                st.markdown(
                    ui(
                        "**AI reviewer findings and correction approaches**",
                        "**Constats du réviseur IA et approches correctives**",
                    )
                )

                for index, finding in enumerate(structured_findings, start=1):
                    if not isinstance(finding, dict):
                        continue

                    heading = finding.get("description", f"Finding {index}")
                    category = finding.get("category", "Uncategorized")

                    with st.expander(f"{index}. [{category}] {heading}"):
                        st.markdown(ui("**Source evidence**", "**Éléments de preuve de la source**"))
                        st.json(finding.get("source_evidence", []))

                        st.markdown(ui("**Observed evidence gap**", "**Lacune observée dans les preuves**"))
                        st.write(finding.get("evidence_observed", ""))

                        st.markdown(ui("**Consequence**", "**Conséquence**"))
                        st.write(finding.get("consequence", ""))

                        st.markdown(ui("**Two correction approaches**", "**Deux approches correctives**"))
                        approaches = finding.get("correction_approaches", [])
                        if isinstance(approaches, list):
                            for approach_index, approach in enumerate(
                                approaches, start=1
                            ):
                                st.markdown(f"{approach_index}. {approach}")

            # Historical analysis files may still contain legacy fields.
            elif review.get("issues") or review.get("recommendations"):
                st.markdown(
                    ui(
                        "**Historical reviewer feedback**",
                        "**Commentaires historiques du réviseur**",
                    )
                )
                if review.get("issues"):
                    st.json(review["issues"], expanded=False)
                if review.get("recommendations"):
                    st.json(review["recommendations"], expanded=False)

            if evaluation.get("limitations"):
                st.caption(evaluation["limitations"])


def observability_page():
    hero()
    section(ui("Observability — model execution and resource metrics", "Observabilité — exécution des modèles et mesures des ressources"))

    st.caption(
        ui(
            "These are persisted measurements from completed or partially completed analyses. Local API cost excludes hardware and electricity.",
            "Ces mesures proviennent d’analyses terminées ou partiellement terminées et ont été enregistrées. Le coût de l’API locale exclut le matériel et l’électricité.",
        )
    )

    history = get_batch_history()
    selected = batch_selector(history, "mission_observability_batch")

    if selected is None:
        return

    analyses = get_analysis_payloads(selected["path"])

    if not analyses:
        st.warning(ui("No analysis files are available for this batch.", "Aucun fichier d’analyse n’est disponible pour ce lot."))
        return

    rows = []
    call_rows = []

    for path, payload in analyses:
        document = as_dict(payload.get("document"))
        obs = as_dict(payload.get("observability"))
        filename = document.get("filename", path.parent.name)

        rows.append({
            "Document": filename,
            "Provider": obs.get("provider", ui("Not recorded", "Non enregistré")),
            "Model": obs.get("model", ui("Not recorded", "Non enregistré")),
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

    st.markdown(ui("### Per-document execution", "### Exécution par document"))
    observability_display = pd.DataFrame(rows).rename(columns={
        "Document": ui("Document", "Document"),
        "Provider": ui("Provider", "Fournisseur"),
        "Model": ui("Model", "Modèle"),
        "LLM calls": ui("LLM calls", "Appels LLM"),
        "Successful": ui("Successful", "Réussis"),
        "Failed": ui("Failed", "Échoués"),
        "Workflow seconds": ui("Workflow seconds", "Durée du flux (secondes)"),
        "Input tokens": ui("Input tokens", "Jetons en entrée"),
        "Output tokens": ui("Output tokens", "Jetons en sortie"),
        "Total tokens": ui("Total tokens", "Total des jetons"),
        "Local API cost USD": ui("Local API cost USD", "Coût de l’API locale (USD)"),
    })
    st.dataframe(
        observability_display,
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
    cols[0].metric(ui("LLM calls", "Appels LLM"), total_calls)
    cols[1].metric(ui("Successful calls", "Appels réussis"), successful_calls)
    cols[2].metric(ui("Failed calls", "Appels échoués"), failed_calls)

    if call_rows:
        st.markdown(ui("### Individual model calls", "### Appels individuels au modèle"))
        st.dataframe(
            pd.DataFrame(call_rows),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.warning(
            ui("Individual call details were not persisted for this batch.", "Les détails des appels individuels n’ont pas été enregistrés pour ce lot.")
        )

    st.markdown(ui("### Cost and measurement notes", "### Notes sur les coûts et les mesures"))
    st.write(
        ui(
            "Local Ollama inference has no per-token API charge. Electricity, hardware depreciation and local infrastructure costs are not included.",
            "L’inférence locale avec Ollama n’entraîne aucun frais d’API par jeton. L’électricité, la dépréciation du matériel et les coûts d’infrastructure locale ne sont pas inclus.",
        )
    )
    st.write(
        ui(
            "Token totals are only meaningful where the model runtime supplied token usage metadata. Missing values are not treated as zero.",
            "Le total des jetons est significatif uniquement lorsque l’environnement du modèle fournit les métadonnées d’utilisation. Les valeurs manquantes ne sont pas considérées comme égales à zéro.",
        )
    )


def reports_page():
    hero()
    section(ui("Audit & Reports — persisted artifacts", "Audit et rapports — artefacts enregistrés"))

    history = get_batch_history()
    selected = batch_selector(history, "mission_reports_batch")

    if selected is None:
        return

    batch_id = selected["batch_id"]
    batch_dir = selected["path"]
    summary, reports = load_batch(batch_dir)

    if not summary and not reports:
        st.info(ui("No reports are available for this batch.", "Aucun rapport n’est disponible pour ce lot."))
        return

    st.markdown(ui("### Batch summary", "### Résumé du lot"))
    st.download_button(
        ui("Download batch summary JSON", "Télécharger le résumé JSON du lot"),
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
                f"{ui('Download', 'Télécharger')} {path.name}",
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
            ui("Download portfolio CSV", "Télécharger le portefeuille au format CSV"),
            data=buffer.getvalue().encode("utf-8"),
            file_name=f"{batch_id}_portfolio.csv",
            mime="text/csv",
            use_container_width=True,
        )

    st.caption(f"{ui('Persisted batch directory', 'Dossier du lot enregistré')}: {batch_dir}")


with st.sidebar:
    st.markdown(
        '<div style="padding:10px 4px 18px"><div style="font-size:2rem;font-weight:900;letter-spacing:-.06em;color:#ff">RP<span style="color:#FFE600">.</span></div><div style="font-size:.72rem;letter-spacing:.16em;color:#C4C4CD">RFPILOT AI</div></div>',
        unsafe_allow_html=True,
    )
    st.caption(ui("INTELLIGENT RFP ANALYSIS", "ANALYSE INTELLIGENTE DES APPELS D’OFFRES"))
    page = st.radio(ui("NAVIGATION", "NAVIGATION"), NAV, label_visibility="collapsed")
    st.divider()
    st.markdown(ui("**Runtime**", "**Environnement d’exécution**"))
    st.markdown(
        f'<span class="rp-chip">{ui("Local AI", "IA locale")}</span>'
        f'<span class="rp-chip">{ui("Multi-agent", "Multi-agents")}</span>',
        unsafe_allow_html=True,
    )
    st.caption(ui("Designed in Montréal · Canada", "Conçu à Montréal · Canada"))
    st.divider()
    if st.session_state.get("latest_batch_id"):
        st.caption(ui("Active batch", "Lot actif"))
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
