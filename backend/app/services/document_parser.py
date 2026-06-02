"""Document parsing — extract text from PDF and DOCX files."""

import fitz  # PyMuPDF
from docx import Document as DocxDocument


def parse_pdf(file_path: str) -> list[dict]:
    """Parse PDF and return list of {page_number, text}."""
    pages = []
    doc = fitz.open(file_path)
    for i, page in enumerate(doc):
        text = page.get_text("text")
        if text.strip():
            pages.append({"page_number": i + 1, "text": text.strip()})
    doc.close()
    return pages


def parse_docx(file_path: str) -> list[dict]:
    """Parse DOCX and return list of {page_number, text}.

    DOCX has no real page concept, so we treat paragraphs as logical pages
    grouped by ~2000 chars each.
    """
    doc = DocxDocument(file_path)
    full_text = "\n".join(p.text for p in doc.paragraphs if p.text.strip())

    # Split into logical pages
    pages = []
    page_num = 1
    chars_per_page = 2000
    for i in range(0, len(full_text), chars_per_page):
        chunk = full_text[i : i + chars_per_page].strip()
        if chunk:
            pages.append({"page_number": page_num, "text": chunk})
            page_num += 1
    return pages


def parse_document(file_path: str, file_type: str) -> list[dict]:
    """Parse a document and return list of {page_number, text}."""
    if file_type == "pdf":
        return parse_pdf(file_path)
    elif file_type == "docx":
        return parse_docx(file_path)
    else:
        raise ValueError(f"Unsupported file type: {file_type}")
