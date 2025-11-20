#!/usr/bin/env python3
"""Quick script to verify API key is loaded correctly"""

import os
from dotenv import load_dotenv
import anthropic

print("=" * 60)
print("API Key Verification")
print("=" * 60)

# Load environment variables
load_dotenv()
api_key = os.environ.get("ANTHROPIC_API_KEY", "")

if not api_key:
    print("❌ ERROR: No API key found in environment")
    print("\nMake sure your .env file contains:")
    print("  ANTHROPIC_API_KEY=your_key_here")
    exit(1)

# Clean up the key
api_key = api_key.strip().replace('\n', '').replace('\r', '')

print(f"\n✓ API key found")
print(f"  Length: {len(api_key)} characters")
print(f"  Starts with: {api_key[:20]}...")
print(f"  Ends with: ...{api_key[-20:]}")
print(f"  Format check: {'✓ Valid' if api_key.startswith('sk-ant-') else '✗ Invalid'}")

# Try to initialize the client
print("\n" + "=" * 60)
print("Testing API Key...")
print("=" * 60)

try:
    client = anthropic.Anthropic(api_key=api_key)
    # Make a simple test call (using the same model as the app)
    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=10,
        messages=[{"role": "user", "content": "Say 'test'"}]
    )
    print("✓ API key is VALID and working!")
    print("  The key can successfully authenticate with Anthropic API")
    print("\n⚠ IMPORTANT: If your Flask app is still showing errors,")
    print("  you need to RESTART the Flask app to load the new .env file.")
    print("\n  Stop the app (Ctrl+C) and restart:")
    print("    python app.py")
except anthropic.AuthenticationError as e:
    print("✗ Authentication FAILED")
    print(f"  Error: {e}")
    print("\n  The API key format looks correct but authentication failed.")
    print("  Please verify:")
    print("  1. The key is correct (copy from Anthropic console)")
    print("  2. The key is on a single line in .env file")
    print("  3. There are no extra spaces or characters")
except Exception as e:
    print(f"✗ Error: {e}")
    print("  Could not verify the API key")

print("=" * 60)

