"""
Setup verification script for Voice Agent RAG improvements.

This script checks:
1. Environment variables are set
2. Pinecone index exists and has data
3. Cohere API is accessible
4. RAG pipeline is working

Usage:
    python verify_setup.py
"""

import os
import sys
from dotenv import load_dotenv

load_dotenv()


def check_env_vars():
    """Verify required environment variables are set."""
    print("\n" + "=" * 80)
    print("1. CHECKING ENVIRONMENT VARIABLES")
    print("=" * 80)
    
    required_vars = ["COHERE_API_KEY", "PINECONE_API_KEY"]
    all_good = True
    
    for var in required_vars:
        value = os.getenv(var)
        if value:
            masked = value[:8] + "..." + value[-4:] if len(value) > 12 else "***"
            print(f"✓ {var}: {masked}")
        else:
            print(f"✗ {var}: NOT SET")
            all_good = False
    
    return all_good


def check_pinecone():
    """Verify Pinecone connection and index status."""
    print("\n" + "=" * 80)
    print("2. CHECKING PINECONE INDEX")
    print("=" * 80)
    
    try:
        from pinecone import Pinecone
        
        pc = Pinecone(api_key=os.getenv("PINECONE_API_KEY"))
        index_name = "institute-knowledge-base"
        
        # List indexes
        existing = [idx.name for idx in pc.list_indexes()]
        
        if index_name in existing:
            print(f"✓ Index '{index_name}' exists")
            
            # Get index stats
            index = pc.Index(index_name)
            stats = index.describe_index_stats()
            
            total_vectors = stats.get("total_vector_count", 0)
            if hasattr(stats, "total_vector_count"):
                total_vectors = stats.total_vector_count
            
            print(f"✓ Total vectors: {total_vectors}")
            
            if total_vectors == 0:
                print("⚠ WARNING: Index has no vectors!")
                print("  Run: python -m src.scripts.ingest_real_files")
                return False
            elif total_vectors < 10:
                print(f"⚠ WARNING: Only {total_vectors} vectors (expected more)")
                print("  Consider re-ingesting: python -m src.scripts.ingest_real_files")
                return True
            else:
                print(f"✓ Index is properly populated ({total_vectors} vectors)")
                return True
        else:
            print(f"✗ Index '{index_name}' does not exist")
            print("  Run: python ingest.py")
            return False
            
    except Exception as e:
        print(f"✗ Error checking Pinecone: {e}")
        return False


def check_cohere():
    """Verify Cohere API access."""
    print("\n" + "=" * 80)
    print("3. CHECKING COHERE API")
    print("=" * 80)
    
    try:
        import cohere
        
        co = cohere.Client(os.getenv("COHERE_API_KEY"))
        
        # Test embedding
        print("Testing embedding API...")
        test_emb = co.embed(
            texts=["test"],
            model="embed-english-v3.0",
            input_type="search_query",
        )
        
        if test_emb.embeddings:
            print(f"✓ Embedding API working (dimension: {len(test_emb.embeddings[0])})")
        else:
            print("✗ Embedding API returned no results")
            return False
        
        # Test chat
        print("Testing chat API...")
        test_chat = co.chat(
            model="command-r-08-2024",
            message="Hello",
            max_tokens=50,
        )
        
        if test_chat.text:
            print(f"✓ Chat API working")
        else:
            print("✗ Chat API returned no results")
            return False
        
        return True
        
    except Exception as e:
        print(f"✗ Error checking Cohere: {e}")
        return False


def check_rag_pipeline():
    """Test the actual RAG pipeline."""
    print("\n" + "=" * 80)
    print("4. TESTING RAG PIPELINE")
    print("=" * 80)
    
    try:
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))
        from tools.rag import retrieve_institute_context
        
        test_query = "What is IIIT Una?"
        print(f"Testing query: '{test_query}'")
        
        response = retrieve_institute_context(test_query)
        response_length = len(response)
        
        print(f"✓ Response received: {response_length} characters")
        
        if response_length < 50:
            print("⚠ WARNING: Response is very short")
            print(f"  Response: {response}")
            return False
        elif "error" in response.lower() or "trouble" in response.lower():
            print("✗ Error in response:")
            print(f"  {response[:200]}")
            return False
        else:
            print("✓ RAG pipeline is working correctly")
            print(f"\nSample response preview:")
            print(f"  {response[:200]}...")
            return True
            
    except Exception as e:
        print(f"✗ Error testing RAG pipeline: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all verification checks."""
    print("\n" + "=" * 80)
    print("VOICE AGENT SETUP VERIFICATION")
    print("=" * 80)
    
    results = {
        "Environment Variables": check_env_vars(),
        "Pinecone Index": check_pinecone(),
        "Cohere API": check_cohere(),
        "RAG Pipeline": check_rag_pipeline(),
    }
    
    print("\n" + "=" * 80)
    print("VERIFICATION SUMMARY")
    print("=" * 80)
    
    for check, passed in results.items():
        status = "✓ PASSED" if passed else "✗ FAILED"
        print(f"{check}: {status}")
    
    all_passed = all(results.values())
    
    print("\n" + "=" * 80)
    if all_passed:
        print("✓ ALL CHECKS PASSED - Your voice agent is ready!")
        print("=" * 80)
        print("\nNext steps:")
        print("1. Start the server: uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload")
        print("2. Test with Vapi by asking curriculum questions")
        print("3. Monitor logs for 'Synthesised answer (XXX chars)' - should be 300-800 chars")
    else:
        print("✗ SOME CHECKS FAILED")
        print("=" * 80)
        print("\nAction required:")
        if not results["Environment Variables"]:
            print("- Set missing environment variables in .env file")
        if not results["Pinecone Index"]:
            print("- Run: python -m src.scripts.ingest_real_files")
        if not results["Cohere API"]:
            print("- Check your Cohere API key and quota")
        if not results["RAG Pipeline"]:
            print("- Review error messages above")
    
    print()
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
