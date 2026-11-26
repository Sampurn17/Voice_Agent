"""Test all curriculum queries to ensure complete coverage."""
from src.tools.rag import retrieve_institute_context

test_queries = [
    # CSE Tests
    ("CSE 3rd semester subjects", "CSE"),
    ("Computer Science 1st semester curriculum", "CSE"),
    ("What subjects are in 5th semester CSE?", "CSE"),
    
    # Data Science Tests  
    ("Data Science 3rd semester subjects", "DS"),
    ("DS 1st semester curriculum", "DS"),
    ("What courses are in 4th semester Data Science?", "DS"),
    
    # Cyber Security Tests
    ("Cyber Security 3rd semester subjects", "CY"),
    ("CY 1st semester curriculum", "CY"),
    ("What are the 5th semester Cyber Security courses?", "CY"),
    
    # ECE Tests (already working)
    ("ECE 3rd semester subjects", "ECE"),
    ("Electronics 1st semester curriculum", "ECE"),
    
    # PG Tests
    ("M.Tech 1st semester subjects", "PG"),
    ("Postgraduate curriculum", "PG"),
]

print("=" * 80)
print("TESTING ALL CURRICULUM QUERIES")
print("=" * 80)

for query, branch in test_queries:
    print(f"\n{'=' * 80}")
    print(f"Query: {query} [{branch}]")
    print("=" * 80)
    
    try:
        result = retrieve_institute_context(query)
        length = len(result)
        
        # Check if response contains relevant semester info
        has_semester = any(word in result for word in ['SEMESTER', 'semester', 'Semester'])
        has_subjects = any(word in result for word in ['subject', 'course', 'Code', 'Programming', 'Engineering'])
        
        status = "✅ GOOD" if (has_semester or has_subjects) and length > 200 else "⚠ CHECK"
        
        print(f"Status: {status}")
        print(f"Length: {length} chars")
        print(f"Has Semester Info: {has_semester}")
        print(f"Has Subject Info: {has_subjects}")
        print(f"\nPreview (first 300 chars):")
        print(result[:300])
        
    except Exception as e:
        print(f"❌ ERROR: {e}")

print(f"\n{'=' * 80}")
print("TEST COMPLETE")
print("=" * 80)
