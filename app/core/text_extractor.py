from typing import Optional
from pathlib import Path
import pypdf


def extract_text(file_path: str, content_type: str) -> str:
    path = Path(file_path)
    suffix = path.suffix.lower()

    if suffix == ".pdf":
        return _extract_pdf_text(path)
    elif suffix in (".png", ".jpg", ".jpeg"):
        return _extract_image_text(path)
    else:
        raise ValueError(f"Unsupported file type: {suffix}")


def _extract_pdf_text(path: Path) -> str:
    text_parts = []
    with open(path, "rb") as f:
        reader = pypdf.PdfReader(f)
        for page in reader.pages:
            try:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
            except Exception:
                continue
    return "\n".join(text_parts)


def _extract_image_text(path: Path) -> str:
    try:
        from PIL import Image
        import pytesseract
        img = Image.open(path)
        text = pytesseract.image_to_string(img)
        return text
    except Exception:
        return ""
