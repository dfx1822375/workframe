from pathlib import Path
import importlib

from workframe.model import Document, Section


def extract_pdf(path: Path) -> Document:
    backend = None
    backend_name = ""
    try:
        import pymupdf as backend
        backend_name = "pymupdf"
    except ImportError:
        try:
            import fitz as backend
            backend_name = "fitz"
        except ImportError as exc:
            raise RuntimeError(
                "缺少 PDF 解析依赖，请先安装 PyMuPDF；如果环境里存在无关的 fitz 包，请先卸载它。"
            ) from exc

    if backend is None:
        raise RuntimeError(
            "无法初始化 PDF 解析模块，请检查 PyMuPDF 安装是否完整。"
        )

    if not hasattr(backend, "open"):
        fallback_backend = _load_fitz_submodule()
        if fallback_backend is None:
            raise RuntimeError(
                "当前导入的 {0} 模块不包含 open 方法，极可能导入到了错误的同名包，"
                "或者当前 PyMuPDF 安装不完整。".format(backend_name)
            )
        backend = fallback_backend

    pdf = _open_pdf_backend(backend, str(path))
    sections = []

    try:
        for index, page in enumerate(pdf, start=1):
            page_text = _normalize_pdf_text(page.get_text("text"))
            if not page_text:
                continue
            paragraphs = [item for item in page_text.split("\n\n") if item.strip()]
            sections.append(
                Section(
                    title="page_{0}".format(index),
                    paragraphs=paragraphs,
                )
            )
    finally:
        pdf.close()

    if not sections:
        sections = [Section(title=path.stem, paragraphs=["(empty pdf)"])]

    return Document(title=path.stem, source_format="pdf", sections=sections)


def _normalize_pdf_text(text: str) -> str:
    lines = [line.strip() for line in text.splitlines()]
    compact = []
    blank_count = 0

    for line in lines:
        if not line:
            blank_count += 1
            if blank_count == 1:
                compact.append("")
            continue
        blank_count = 0
        compact.append(" ".join(line.split()))

    return "\n".join(compact).strip()


def _load_fitz_submodule():
    try:
        return importlib.import_module("fitz.fitz")
    except ImportError:
        return None


def _open_pdf_backend(backend, path: str):
    if hasattr(backend, "open"):
        return backend.open(path)
    if hasattr(backend, "Document"):
        return backend.Document(path)
    raise RuntimeError(
        "当前 PDF 解析模块既不提供 open，也不提供 Document，无法打开文件。"
    )
