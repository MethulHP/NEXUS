
import os

from neo4j import Driver

from app.db.neo4j import get_neo4j_driver


# Only these node labels can be created by this service.
ENTITY_LABELS = {
    "Service",
    "API",
    "Database",
    "Component",
    "Technology",
    "Configuration",
    "Deployment",
    "Infrastructure",
}

# Only these relationship types can be created.
RELATIONSHIP_TYPES = {
    "EXPOSES",
    "CALLS",
    "DEPENDS_ON",
    "USES",
    "PART_OF",
    "READS_FROM",
    "WRITES_TO",
    "COMMUNICATES_WITH",
    "SUPPORTED_BY",
}


def _get_database() -> str:
    return os.getenv("NEO4J_DATABASE", "neo4j")


def _validate_entity_type(entity_type: str) -> None:
    if entity_type not in ENTITY_LABELS:
        raise ValueError(f"Unsupported entity type: {entity_type}")


def _validate_properties(properties: dict | None) -> dict:
    if properties is None:
        return {}

    if not isinstance(properties, dict):
        raise ValueError("Properties must be a dictionary")

    # The graph service controls the node ID.
    clean_properties = {
        key: value
        for key, value in properties.items()
        if key != "id"
    }

    return clean_properties


def upsert_entity(
    entity_type: str,
    entity_id: str,
    properties: dict | None = None,
) -> dict:
    """
    Create an entity if it doesn't exist.
    Update its properties if it already exists.
    """

    _validate_entity_type(entity_type)

    if not entity_id:
        raise ValueError("Entity ID cannot be empty")

    clean_properties = _validate_properties(properties)

    driver = get_neo4j_driver()

    query = f"""
    MERGE (entity:{entity_type} {{id: $entity_id}})
    SET entity += $properties
    RETURN entity.id AS id, labels(entity) AS labels
    """

    with driver.session(database=_get_database()) as session:
        result = session.run(
            query,
            entity_id=entity_id,
            properties=clean_properties,
        ).single()

    return {
        "id": result["id"],
        "labels": result["labels"],
    }


def upsert_evidence(
    evidence_id: str,
    properties: dict | None = None,
) -> dict:
    """
    Create or update an Evidence node.

    Evidence stores references to PostgreSQL document chunks.
    It does not store the full document content.
    """

    if not evidence_id:
        raise ValueError("Evidence ID cannot be empty")

    clean_properties = _validate_properties(properties)

    driver = get_neo4j_driver()

    query = """
    MERGE (evidence:Evidence {id: $evidence_id})
    SET evidence += $properties
    RETURN evidence.id AS id, labels(evidence) AS labels
    """

    with driver.session(database=_get_database()) as session:
        result = session.run(
            query,
            evidence_id=evidence_id,
            properties=clean_properties,
        ).single()

    return {
        "id": result["id"],
        "labels": result["labels"],
    }


def create_relationship(
    source_type: str,
    source_id: str,
    relationship_type: str,
    target_type: str,
    target_id: str,
    properties: dict | None = None,
) -> dict:
    """
    Connect two existing graph nodes.

    Both nodes must exist before the relationship is created.
    """

    _validate_entity_type(source_type)
    _validate_entity_type(target_type)

    if relationship_type not in RELATIONSHIP_TYPES:
        raise ValueError(
            f"Unsupported relationship type: {relationship_type}"
        )

    if not source_id or not target_id:
        raise ValueError("Source and target IDs are required")

    clean_properties = _validate_properties(properties)

    driver = get_neo4j_driver()

    query = f"""
    MATCH (source:{source_type} {{id: $source_id}})
    MATCH (target:{target_type} {{id: $target_id}})
    MERGE (source)-[relationship:{relationship_type}]->(target)
    SET relationship += $properties
    RETURN type(relationship) AS relationship_type
    """

    with driver.session(database=_get_database()) as session:
        result = session.run(
            query,
            source_id=source_id,
            target_id=target_id,
            properties=clean_properties,
        ).single()

    if result is None:
        raise ValueError(
            "Could not create relationship. "
            "Check that both source and target nodes exist."
        )

    return {
        "source_id": source_id,
        "relationship": result["relationship_type"],
        "target_id": target_id,
    }


def link_entity_to_evidence(
    entity_type: str,
    entity_id: str,
    evidence_id: str,
) -> dict:
    """
    Link an engineering entity to the evidence supporting it.
    """

    _validate_entity_type(entity_type)

    if not entity_id or not evidence_id:
        raise ValueError("Entity ID and evidence ID are required")

    driver = get_neo4j_driver()

    query = f"""
    MATCH (entity:{entity_type} {{id: $entity_id}})
    MATCH (evidence:Evidence {{id: $evidence_id}})
    MERGE (entity)-[:SUPPORTED_BY]->(evidence)
    RETURN entity.id AS entity_id,
           evidence.id AS evidence_id
    """

    with driver.session(database=_get_database()) as session:
        result = session.run(
            query,
            entity_id=entity_id,
            evidence_id=evidence_id,
        ).single()

    if result is None:
        raise ValueError(
            "Could not link entity to evidence. "
            "Check that both nodes exist."
        )

    return {
        "entity_id": result["entity_id"],
        "evidence_id": result["evidence_id"],
        "relationship": "SUPPORTED_BY",
    }


def get_graph_summary() -> dict:
    """
    Return the number of nodes grouped by their labels.
    """

    driver: Driver = get_neo4j_driver()

    query = """
    MATCH (node)
    UNWIND labels(node) AS label
    RETURN label, count(node) AS count
    ORDER BY label
    """

    with driver.session(database=_get_database()) as session:
        records = session.run(query)

        node_counts = {
            record["label"]: record["count"]
            for record in records
        }

    return {
        "node_counts": node_counts,
        "total_nodes": sum(node_counts.values()),
    }
