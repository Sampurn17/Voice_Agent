"""
Test retrieval for all branches and administration files
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from dotenv import load_dotenv
load_dotenv()

from tools.rag import retrieve_institute_context

def test_all_branches():
    queries = [
        "CSE second semester curriculum",
        "ECE third semester curriculum what does it cover",
        "Computer Science Data Science CSEDS curriculum",
        "PG curriculum postgraduate courses",
        "hostel facilities",
        "fee structure",
        "placement statistics",
    ]
    
    print("=" * 80)
    print("Testing All Branches and Administration Files")
    print("=" * 80)
    
    for query in queries:
        print(f"\n\nQUERY: {query}")
        print("-" * 80)
        result = retrieve_institute_context(query)
        print(f"RESULT ({len(result)} chars):")
        print(result[:300] + "..." if len(result) > 300 else result)
        print("-" * 80)

if __name__ == "__main__":
    test_all_branches()
