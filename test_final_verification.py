"""
Final verification test - simulating the actual conversation
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from dotenv import load_dotenv
load_dotenv()

from tools.rag import retrieve_institute_context

def simulate_conversation():
    print("=" * 80)
    print("SIMULATING ACTUAL CONVERSATION")
    print("=" * 80)
    
    # User's actual query
    query = "BTech cybersecurity third and fourth semester curriculum with credits for 2025 admission batch"
    
    print(f"\n👤 USER: {query}")
    print("\n🤖 ASSISTANT:")
    result = retrieve_institute_context(query)
    print(result)
    print(f"\n📊 Response length: {len(result)} characters")
    print(f"📊 Word count: {len(result.split())} words")
    
    # Check length is reasonable for voice
    if len(result) < 1000:
        print("✅ Response is appropriately concise for voice!")
    else:
        print("⚠️ Response might be too long for voice interaction")

if __name__ == "__main__":
    simulate_conversation()
