"""
Search for CSE semester 2 in the index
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

# Try different query formulations
queries = [
    "CSE semester 2 second semester subjects",
    "Computer Science Engineering semester II curriculum",
    "CSE IIITUGCSE24 second semester courses",
]

for query in queries:
    print("\n" + "=" * 80)
    print(f"QUERY: {query}")
    print("=" * 80)
    
    embed_response = co.embed(
        texts=[query],
        model="embed-english-v3.0",
        input_type="search_query",
    )
    query_vector = embed_response.embeddings[0]
    
    results = index.query(
        vector=query_vector,
        top_k=20,
        include_metadata=True
    )
    
    # Find semester 2 matches
    sem2_found = False
    for i, match in enumerate(results.get("matches", []), 1):
        text = match.get("metadata", {}).get("text", "")
        text_lower = text.lower()
        
        if 'semester ii' in text_lower and 'cse' in text_lower:
            print(f"\n✓ Match #{i} - Score: {match.get('score', 0):.4f}")
            print(f"Text: {text[:500]}")
            sem2_found = True
            break
    
    if not sem2_found:
        print("❌ No Semester II data found in top 20 results")
