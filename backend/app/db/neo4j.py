
import os
from pathlib import Path
from functools import lru_cache

import truststore

# Use Windows' native certificate store.
# This must happen before the Neo4j driver creates SSL connections.
truststore.inject_into_ssl()

from dotenv import load_dotenv
from neo4j import GraphDatabase

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(ENV_FILE)


@lru_cache(maxsize=1)
def get_neo4j_driver():
    uri = (os.getenv("NEO4J_URI") or "").strip()
    username = (os.getenv("NEO4J_USERNAME") or "").strip()
    password = os.getenv("NEO4J_PASSWORD") or ""

    if not all([uri, username, password]):
        raise ValueError("Neo4j credentials are missing from .env")

    return GraphDatabase.driver(
        uri,
        auth=(username, password),
        connection_timeout=10.0,
    )


def close_neo4j_driver():
    """Close the cached Neo4j driver and clear its cache entry."""
    if get_neo4j_driver.cache_info().currsize:
        driver = get_neo4j_driver()
        try:
            driver.close()
        finally:
            get_neo4j_driver.cache_clear()


def verify_neo4j_connection():
    driver = get_neo4j_driver()
    driver.verify_connectivity()

    return {
        "connected": True,
        "database": (os.getenv("NEO4J_DATABASE") or "neo4j").strip(),
    }
