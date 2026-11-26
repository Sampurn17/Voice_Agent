"""
Test specific semester queries for all branches
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from dotenv import load_dotenv
load_dotenv()

from tools.rag import retrieve_institute_context

def test_specific_queries():
    queries = [
        # Specific semester queries
        "ECE third semester subjects",
        "CSE second semester subjects list",
        "Computer Science Data Science third semester curriculum",
        "Cybersecurity fourth semester with credits",
        
        # Overview queries
        "What does ECE third semester cover overall",
        "Tell me about CSE second semester curriculum",
    ]
    
    print("=" * 80)
    print("Testing Specific Semester Queries")
    print("=" * 80)
    
    for query in queries:
        print(f"\n\nQUERY: {query}")
        print("-" * 80)
        result = retrieve_institute_context(query)
        print(f"RESULT ({len(result)} chars):")
        print(result)
        print("-" * 80)

if __name__ == "__main__":
    test_specific_queries()
