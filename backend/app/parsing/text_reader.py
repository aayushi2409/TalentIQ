"""Extract plain text from PDF (PyMuPDF) and DOCX (python-docx) files."""
import io

MAX_CHARS = 200_000  # protects the database and the models from huge documents


class TextExtractionError(RuntimeError):
    pass


def read_pdf(content: bytes) -> str:
    import fitz  # PyMuPDF

    try:
        with fitz.open(stream=content, filetype="pdf") as doc:
            if doc.needs_pass:
                raise TextExtractionError("The PDF is password protected.")
            return "\n".join(page.get_text("text") for page in doc)
    except TextExtractionError:
        raise
    except Exception as exc:
        raise TextExtractionError(f"Could not read PDF: {exc}") from exc


def read_docx(content: bytes) -> str:
    import docx

    try:
        document = docx.Document(io.BytesIO(content))
        parts = [p.text for p in document.paragraphs]
        for table in document.tables:  # resumes often use tables for layout
            for row in table.rows:
                parts.extend(cell.text for cell in row.cells)
        return "\n".join(parts)
    except Exception as exc:
        raise TextExtractionError(f"Could not read DOCX: {exc}") from exc


def extract_text(content: bytes, file_type: str) -> str:
    text = read_pdf(content) if file_type == "pdf" else read_docx(content)
    text = text.replace("\x00", "").strip()
    if len(text) < 30:
        raise TextExtractionError("No readable text found (scanned image PDFs need OCR, which is not supported).")
    return text[:MAX_CHARS]
