
from app.services.embedding_service import get_embedding_service

embedding_service = get_embedding_service()

text = "The authentication service manages user login and access tokens."

embedding = embedding_service.embed_query(text)

print("Embedding dimensions:", len(embedding))
print("First 10 values:", embedding[:10])
print("Embedding generated successfully!")
