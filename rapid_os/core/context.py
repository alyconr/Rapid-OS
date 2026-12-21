from rapid_os.core.paths import CURRENT_DIR, PROJECT_RAPID_DIR


STANDARDS_PRIORITY = [
    "tech-stack.md",
    "topology.md",
    "architecture.md",
    "security.md",
    "design.md",
    "business.md",
    "coding-rules.md",
]


def compose_project_context(
    project_rapid_dir=PROJECT_RAPID_DIR,
    current_dir=CURRENT_DIR,
    priority=STANDARDS_PRIORITY,
    templates_dir=None,
    *,
    harnesses=None,
):
    """Compila estandares, documentos del onboarding y referencias visuales en el contexto de agentes."""
    # Lazy: the adapters import this package.
    from rapid_os.adapters.project_docs import load_project_docs
    from rapid_os.domain.setup import SETUP_DOC_ORDER
    from rapid_os.domain.standard_stamp import strip_standard_stamp

    standards_dir = project_rapid_dir / "standards"
    full_context = ""
    docs = load_project_docs(current_dir, project_rapid_dir, templates_dir)

    for filename in priority:
        if filename == "business.md" and docs.business_supersedes_legacy:
            continue  # doc.business wins over the legacy standard
        path = standards_dir / filename
        if path.exists():
            full_context += (
                f"\n### 🛑 {filename.replace('.md', '').upper().replace('-', ' ')}\n"
            )
            # The stamp of a standard (H-79) is for Rapid OS, not for the agent.
            full_context += strip_standard_stamp(path.read_text(encoding="utf-8")) + "\n"

    # The third-party tools the project chose (`extras` in config.json): when the agent uses them.
    from rapid_os.adapters.extras import extras_context
    from rapid_os.core.paths import TEMPLATES_DIR

    full_context += extras_context(project_rapid_dir, templates_dir or TEMPLATES_DIR, harnesses)

    for doc_id in SETUP_DOC_ORDER:
        doc = docs.managed.get(doc_id) or docs.skipped.get(doc_id)
        if doc is not None:
            full_context += f"\n### 📄 {doc.bank.title.upper()}\n{doc.content}\n"

    vision_meta = current_dir / "references" / "VISION_CONTEXT.md"
    if vision_meta.exists():
        full_context += "\n### 👁️ VISUAL STANDARDS\n" + vision_meta.read_text(
            encoding="utf-8"
        )

    return full_context

