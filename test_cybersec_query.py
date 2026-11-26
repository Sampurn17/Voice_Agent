"""
Test script to verify cybersecurity curriculum retrieval
"""
import os
import sys

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from dotenv import load_dotenv
load_dotenv()

from tools.rag import retrieve_institute_context

def test_queries():
    queries = [
        "BTech cybersecurity third semester curriculum",
        "BTech cybersecurity fourth semester curriculum with credits",
        "cybersecurity 3rd and 4th semester subjects admission batch 2025",
    ]
    
    print("=" * 80)
    print("Testing Cybersecurity Curriculum Queries")
    print("=" * 80)
    
    for query in queries:
        print(f"\n\nQUERY: {query}")
        print("-" * 80)
        result = retrieve_institute_context(query)
        print(f"RESULT ({len(result)} chars):")
        print(result)
        print("-" * 80)

if __name__ == "__main__":
    test_queries()
