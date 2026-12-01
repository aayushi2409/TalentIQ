"""Upload validation: extension, size and *content* (magic bytes), never trusting the filename alone."""
import io
import zipfile

ALLOWED_EXTENSIONS = {".pdf": "pdf", ".docx": "docx"}


class FileValidationError(ValueError):
    pass


def validate_upload(filename: str, content: bytes, max_bytes: int) -> str:
    """Return the file type ('pdf' or 'docx') or raise FileValidationError."""
    name = (filename or "").lower()
    ext = next((e for e in ALLOWED_EXTENSIONS if name.endswith(e)), None)
    if ext is None:
        raise FileValidationError("Only PDF and DOCX files are accepted.")
    if len(content) == 0:
        raise FileValidationError("The file is empty.")
    if len(content) > max_bytes:
        raise FileValidationError(f"File is larger than the {max_bytes // (1024 * 1024)} MB limit.")
    if ext == ".pdf":
        if not content.startswith(b"%PDF-"):
            raise FileValidationError("File content is not a valid PDF.")
    else:
        if not content.startswith(b"PK\x03\x04"):
            raise FileValidationError("File content is not a valid DOCX.")
        try:
            with zipfile.ZipFile(io.BytesIO(content)) as z:
                if "word/document.xml" not in z.namelist():
                    raise FileValidationError("File content is not a valid DOCX.")
        except zipfile.BadZipFile:
            raise FileValidationError("File content is not a valid DOCX.")
    return ALLOWED_EXTENSIONS[ext]
