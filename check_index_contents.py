"""
Check what's actually indexed in Pinecone for different branches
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

def check_indexed_content():
    queries = [
        "ECE electronics communication engineering third semester subject list",
        "CSE computer science second semester curriculum subjects",
        "CSEDS data science semester courses",
    ]
    
    print("=" * 80)
    print("Checking Indexed Content - Top 15 Matches")
    print("=" * 80)
    
    for query in queries:
        print(f"\n\nQUERY: {query}")
        print("-" * 80)
        
        # Embed query
        embed_response = co.embed(
            texts=[query],
            model="embed-english-v3.0",
            input_type="search_query",
        )
        query_vector = embed_response.embeddings[0]
        
        # Get top 15 matches to see what's available
        results = index.query(
            vector=query_vector,
            top_k=15,
            include_metadata=True
        )
        
        for i, match in enumerate(results.get("matches", []), 1):
            score = match.get("score", 0)
            text = match.get("metadata", {}).get("text", "")
            dept = match.get("metadata", {}).get("department", "Unknown")
            
            print(f"\n{i}. Score: {score:.4f} | Dept: {dept}")
            print(f"   Text: {text[:150]}...")

if __name__ == "__main__":
    check_indexed_content()
