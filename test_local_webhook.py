"""
Test script to verify the local webhook endpoint is working.

This simulates what Vapi sends to your webhook.

Usage:
    python test_local_webhook.py
"""

import requests
import json

# Test the webhook with a sample query
WEBHOOK_URL = "http://localhost:8000/vapi/webhook"

test_payloads = [
    {
        "name": "Test 1: Direct query format",
        "payload": {
            "query": "Tell me about the CSE curriculum"
        }
    },
    {
        "name": "Test 2: Tool-calls format",
        "payload": {
            "message": {
                "type": "tool-calls",
                "toolCallList": [
                    {
                        "id": "test-123",
                        "function": {
                            "name": "get_institute_info",
                            "arguments": {
                                "query": "What subjects are in ECE?"
                            }
                        }
                    }
                ]
            }
        }
    },
    {
        "name": "Test 3: Simple question",
        "payload": {
            "query": "What is the fee structure?"
        }
    }
]

print("=" * 80)
print("TESTING LOCAL WEBHOOK ENDPOINT")
print("=" * 80)
print(f"\nWebhook URL: {WEBHOOK_URL}")
print("Make sure your server is running on port 8000!\n")

for test in test_payloads:
    print(f"\n{'=' * 80}")
    print(f"{test['name']}")
    print("=" * 80)
    
    try:
        response = requests.post(
            WEBHOOK_URL,
            json=test['payload'],
            headers={"Content-Type": "application/json"},
            timeout=30
        )
        
        print(f"✓ Status Code: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            result_text = result.get('result', str(result))
            
            print(f"✓ Response Length: {len(result_text)} characters")
            print(f"\n--- Response Preview (first 500 chars) ---")
            print(result_text[:500])
            if len(result_text) > 500:
                print(f"\n... (truncated, {len(result_text) - 500} more characters)")
            print(f"--- End of Response ---")
            
            # Check if response is good
            if len(result_text) > 200:
                print(f"\n✓ GOOD: Response is comprehensive")
            elif "don't have" in result_text.lower() or "no information" in result_text.lower():
                print(f"\n✗ PROBLEM: No information found in knowledge base")
            else:
                print(f"\n⚠ WARNING: Response seems short")
        else:
            print(f"✗ Error: {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("✗ CONNECTION ERROR: Is the server running on port 8000?")
        print("   Start it with: uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload")
        break
    except Exception as e:
        print(f"✗ Error: {e}")

print(f"\n{'=' * 80}")
print("TEST COMPLETE")
print("=" * 80)
