
from uuid import uuid4

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter


DEFAULT_CHUNK_SIZE = 1000
DEFAULT_CHUNK_OVERLAP = 200


def create_document_chunks(
    documents: list[Document],
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP
) -> list[dict]:

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap
    )

    split_documents = text_splitter.split_documents(documents)

    document_chunks = []

    for chunk_index, document in enumerate(split_documents):

        document_chunks.append(
            {
                "chunk_id": str(uuid4()),
                "chunk_index": chunk_index,
                "document_id": document.metadata["document_id"],
                "filename": document.metadata["filename"],
                "file_type": document.metadata["file_type"],
                "page": document.metadata["page"],
                "content": document.page_content,
                "character_count": len(document.page_content)
            }
        )

    return document_chunks
