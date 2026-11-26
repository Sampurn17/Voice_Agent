"""
Debug CSE semester 2 retrieval
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from dotenv import load_dotenv
load_dotenv()

import cohere
from pinecone import Pinecone

co = cohere.Client(os.getenv("COHERE_API_KEY"))
pc = Pinecone(api_key=os.getenv("PINECONE_API_KEY"))
index = pc.Index("institute-knowledge-base")

query = "CSE computer science engineering second semester subject list"

# Embed query
embed_response = co.embed(
    texts=[query],
    model="embed-english-v3.0",
    input_type="search_query",
)
query_vector = embed_response.embeddings[0]

# Get top 15 matches
results = index.query(
    vector=query_vector,
    top_k=15,
    include_metadata=True
)

print("=" * 80)
print(f"QUERY: {query}")
print("=" * 80)

for i, match in enumerate(results.get("matches", []), 1):
    score = match.get("score", 0)
    text = match.get("metadata", {}).get("text", "")
    
    print(f"\n{i}. Score: {score:.4f}")
    print(f"Text: {text[:400]}")
    
    # Check for semester 2 info
    if 'semester ii' in text.lower() or 'semester 2' in text.lower():
        print("   >>> FOUND SEMESTER 2 INFO! <<<")
