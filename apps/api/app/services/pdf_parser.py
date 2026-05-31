from pathlib import Path

from pypdf import PdfReader


class ScannedPdfError(RuntimeError):
    pass


def parse_pdf(path: Path, min_chars_per_page: int = 20) -> list[dict]:
    reader = PdfReader(path)
    pages: list[dict] = []
    low_text_pages = 0

    for index, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if len(text) < min_chars_per_page:
            low_text_pages += 1
        pages.append(
            {
                "page_number": index,
                "text": text,
                "metadata": {
                    "parser": "pypdf",
                    "char_count": len(text),
                },
            }
        )

    if pages and low_text_pages / len(pages) > 0.65:
        raise ScannedPdfError(
            "This PDF appears to contain too little extractable text. It may be scanned and require OCR."
        )

    return pages
