"""Test what Pinecone returns for ECE 3rd semester queries."""
import os
from dotenv import load_dotenv
from pinecone import Pinecone
import cohere

load_dotenv()

co = cohere.Client(os.getenv('COHERE_API_KEY'))
pc = Pinecone(api_key=os.getenv('PINECONE_API_KEY'))
index = pc.Index('institute-knowledge-base')

# Test query
query = "third semester subjects Electronics Communication Engineering ECE SEMESTER III"
print(f"Query: {query}\n")

# Embed and search
emb = co.embed(texts=[query], model='embed-english-v3.0', input_type='search_query').embeddings[0]
results = index.query(vector=emb, top_k=10, include_metadata=True)

print("=" * 80)
print("TOP 10 MATCHES FROM PINECONE:")
print("=" * 80)

for i, match in enumerate(results.matches, 1):
    score = match.score
    metadata = match.metadata
    branch = metadata.get('branch_title', 'N/A')
    source = metadata.get('source_file', 'N/A')
    text_preview = metadata.get('text', '')[:200].replace('\n', ' ')
    
    print(f"\n{i}. SCORE: {score:.4f}")
    print(f"   Branch: {branch}")
    print(f"   Source: {source}")
    print(f"   Preview: {text_preview}...")
    
    # Check if it contains SEMESTER III
    if 'SEMESTER III' in metadata.get('text', ''):
        print(f"   ✓ CONTAINS 'SEMESTER III'")
    if 'ECE' in metadata.get('text', '') or 'Electronics' in metadata.get('text', ''):
        print(f"   ✓ CONTAINS ECE/Electronics")

print("\n" + "=" * 80)
