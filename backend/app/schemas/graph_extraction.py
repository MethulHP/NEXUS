
from typing import Literal

from pydantic import BaseModel, Field


EntityType = Literal[
    "Service",
    "API",
    "Database",
    "Component",
    "Technology",
    "Configuration",
    "Deployment",
    "Infrastructure",
]


RelationshipType = Literal[
    "EXPOSES",
    "CALLS",
    "DEPENDS_ON",
    "USES",
    "PART_OF",
    "READS_FROM",
    "WRITES_TO",
    "COMMUNICATES_WITH",
]


class ExtractedEntity(BaseModel):
    entity_key: str = Field(
        description="Unique key for this entity within the current extraction."
    )

    entity_type: EntityType

    name: str = Field(
        description="Specific technical name of the engineering entity."
    )

    description: str | None = None
    version: str | None = None
    status: str | None = None

    # API-specific properties
    method: str | None = None
    path: str | None = None

    # Configuration-specific properties
    configuration_key: str | None = None
    configuration_value: str | None = None
    environment: str | None = None

    # Deployment and infrastructure properties
    platform: str | None = None


class ExtractedRelationship(BaseModel):
    source_key: str
    relationship_type: RelationshipType
    target_key: str

    confidence: float = Field(
        ge=0.0,
        le=1.0,
        description=(
            "Confidence that the source document supports "
            "this relationship."
        ),
    )


class GraphExtraction(BaseModel):
    entities: list[ExtractedEntity] = Field(default_factory=list)
    relationships: list[ExtractedRelationship] = Field(default_factory=list)
