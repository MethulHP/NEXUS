
from pathlib import Path

import fitz
from langchain_core.documents import Document


def extract_document(
    file_path: Path,
    document_id: str,
    filename: str
) -> list[Document]:

    extension = file_path.suffix.lower()
    extracted_documents = []

    if extension == ".pdf":

        with fitz.open(file_path) as pdf:

            for page_number, page in enumerate(pdf, start=1):

                text = page.get_text("text").strip()

                if not text:
                    continue

                extracted_documents.append(
                    Document(
                        page_content=text,
                        metadata={
                            "document_id": document_id,
                            "filename": filename,
                            "file_type": extension,
                            "page": page_number
                        }
                    )
                )

    elif extension in {".txt", ".md"}:

        text = file_path.read_text(encoding="utf-8-sig").strip()

        if text:
            extracted_documents.append(
                Document(
                    page_content=text,
                    metadata={
                        "document_id": document_id,
                        "filename": filename,
                        "file_type": extension,
                        "page": None
                    }
                )
            )

    else:
        raise ValueError(
            f"Unsupported document format: {extension}"
        )

    return extracted_documents
