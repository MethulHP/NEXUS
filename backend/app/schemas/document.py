from pydantic import BaseModel


class DocumentUploadResponse(BaseModel):
    document_id: str
    filename: str
    file_type: str
    size_bytes: int
    status: str
    extracted_sections: int
    characters_extracted: int
    chunk_count: int

    model_config = {"from_attributes": True}

class DocumentChunkResponse(BaseModel):
    id: str
    document_id: str
    chunk_index: int
    page: int | None
    content: str
    character_count: int

    model_config = {"from_attributes": True}