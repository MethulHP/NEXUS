
from pathlib import Path

import fitz


def extract_document(file_path: Path) -> list[dict]:
    """
    Extract text from PDF, TXT and Markdown documents.

    PDF results preserve individual page numbers.
    TXT and Markdown results are returned as one text section.
    """

    extension = file_path.suffix.lower()

    extracted_pages = []

    # Extract text from PDF files
    if extension == ".pdf":

        with fitz.open(file_path) as document:

            for page_number, page in enumerate(document, start=1):

                text = page.get_text("text").strip()

                extracted_pages.append({
                    "page_number": page_number,
                    "text": text
                })

    # Extract text from TXT and Markdown files
    elif extension in {".txt", ".md"}:

        text = file_path.read_text(
            encoding="utf-8-sig"
        ).strip()

        extracted_pages.append({
            "page_number": None,
            "text": text
        })

    else:
        raise ValueError(
            f"Unsupported document format: {extension}"
        )

    return extracted_pages
