"""
Test script to verify RAG improvements for curriculum queries.

This script tests the improved RAG pipeline to ensure:
1. Longer, more comprehensive responses
2. Better context retrieval
3. No premature truncation

Usage:
    python test_rag_improvements.py
"""

import os
import sys
from dotenv import load_dotenv

load_dotenv()

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from tools.rag import retrieve_institute_context


def test_curriculum_query():
    """Test curriculum-related queries that were causing issues."""
    
    test_queries = [
        "Tell me about the CSE curriculum",
        "What subjects are in ECE?",
        "Tell me about cyber security curriculum",
        "What is the fee structure?",
        "Tell me about hostel rules",
    ]
    
    print("=" * 80)
    print("RAG IMPROVEMENT TEST")
    print("=" * 80)
    print("\nTesting improved RAG pipeline with curriculum queries...")
    print("Expected: Comprehensive answers > 200 characters\n")
    
    for i, query in enumerate(test_queries, 1):
        print(f"\n{'=' * 80}")
        print(f"TEST {i}: {query}")
        print("=" * 80)
        
        try:
            response = retrieve_institute_context(query)
            response_length = len(response)
            
            print(f"\n✓ Response Length: {response_length} characters")
            
            # Check if response is comprehensive (> 200 chars indicates detailed answer)
            if response_length > 200:
                print(f"✓ Status: GOOD - Response is comprehensive")
            elif response_length > 100:
                print(f"⚠ Status: ACCEPTABLE - Response could be more detailed")
            else:
                print(f"✗ Status: TOO SHORT - Response may be insufficient")
            
            print(f"\n--- Response Preview (first 500 chars) ---")
            print(response[:500])
            if len(response) > 500:
                print(f"\n... (truncated, {len(response) - 500} more characters)")
            print(f"--- End of Response Preview ---")
            
        except Exception as e:
            print(f"\n✗ ERROR: {e}")
    
    print(f"\n{'=' * 80}")
    print("TEST COMPLETE")
    print("=" * 80)
    print("\nNOTE: If responses are still too short:")
    print("1. Ensure you re-ingested data: python -m src.scripts.ingest_real_files")
    print("2. Check that COHERE_API_KEY and PINECONE_API_KEY are set in .env")
    print("3. Verify Pinecone index has data (check logs above)")


if __name__ == "__main__":
    test_curriculum_query()
