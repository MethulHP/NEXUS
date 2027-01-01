
from datetime import datetime
from pydantic import BaseModel, Field



class GraphExtractionResponse(BaseModel):
    status: str = "completed"
    chunks_processed: int
    chunks_succeeded: int = 0
    chunks_empty: int = 0
    chunks_skipped: int = 0
    chunks_failed: int = 0
    entities_extracted: int
    relationships_extracted: int
    relationships_skipped: int = 0
    failed_chunk_ids: list[str] = Field(default_factory=list)
    error: str | None = None


class DocumentUploadResponse(BaseModel):
    document_id: str
    filename: str
    file_type: str
    size_bytes: int
    status: str
    extracted_sections: int
    characters_extracted: int
    chunk_count: int
    graph_extraction: GraphExtractionResponse



class DocumentResponse(BaseModel):
    id: str
    filename: str
    file_type: str
    size_bytes: int
    created_at: datetime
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
