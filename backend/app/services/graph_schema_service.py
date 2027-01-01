
from app.db.neo4j import get_neo4j_driver
import os


GRAPH_CONSTRAINTS = [
    """
    CREATE CONSTRAINT service_id_unique IF NOT EXISTS
    FOR (n:Service)
    REQUIRE n.id IS UNIQUE
    """,
    """
    CREATE CONSTRAINT api_id_unique IF NOT EXISTS
    FOR (n:API)
    REQUIRE n.id IS UNIQUE
    """,
    """
    CREATE CONSTRAINT database_id_unique IF NOT EXISTS
    FOR (n:Database)
    REQUIRE n.id IS UNIQUE
    """,
    """
    CREATE CONSTRAINT component_id_unique IF NOT EXISTS
    FOR (n:Component)
    REQUIRE n.id IS UNIQUE
    """,
    """
    CREATE CONSTRAINT technology_id_unique IF NOT EXISTS
    FOR (n:Technology)
    REQUIRE n.id IS UNIQUE
    """,
    """
    CREATE CONSTRAINT configuration_id_unique IF NOT EXISTS
    FOR (n:Configuration)
    REQUIRE n.id IS UNIQUE
    """,
    """
    CREATE CONSTRAINT deployment_id_unique IF NOT EXISTS
    FOR (n:Deployment)
    REQUIRE n.id IS UNIQUE
    """,
    """
    CREATE CONSTRAINT infrastructure_id_unique IF NOT EXISTS
    FOR (n:Infrastructure)
    REQUIRE n.id IS UNIQUE
    """,
    """
    CREATE CONSTRAINT evidence_id_unique IF NOT EXISTS
    FOR (n:Evidence)
    REQUIRE n.id IS UNIQUE
    """,
]


def initialize_graph_schema():
    driver = get_neo4j_driver()
    database = os.getenv("NEO4J_DATABASE", "neo4j")

    with driver.session(database=database) as session:
        for constraint in GRAPH_CONSTRAINTS:
            session.run(constraint).consume()

    return {
        "status": "success",
        "constraints_created": len(GRAPH_CONSTRAINTS),
    }
