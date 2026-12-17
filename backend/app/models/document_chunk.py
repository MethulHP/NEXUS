
from sqlalchemy import String, Integer, Text, ForeignKey
from sqlalchemy.orm import relationship, Mapped, mapped_column
from pgvector.sqlalchemy import Vector
from app.db.database import Base


class DocumentChunk(Base):
    __tablename__ = "document_chunks"
    

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True
    )

    document_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    chunk_index: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    page: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    content: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    character_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )
    
    embedding: Mapped[list[float] | None] = mapped_column(
    Vector(384),
    nullable=True
)

    document: Mapped["Document"] = relationship(
        back_populates="chunks"
    )
