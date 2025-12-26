#!/usr/bin/env python3
"""
Simple script to login to Hugging Face.
Alternative to huggingface-cli login
"""
import sys
from huggingface_hub import login

print("="*60)
print("Hugging Face Login")
print("="*60)
print()
print("Get your token from: https://huggingface.co/settings/tokens")
print()
token = input("Enter your Hugging Face token: ").strip()

if not token:
    print("❌ No token provided")
    sys.exit(1)

try:
    login(token=token)
    print()
    print("✓ Login successful!")
    print("   Your token has been saved to ~/.cache/huggingface/token")
except Exception as e:
    print(f"❌ Login failed: {e}")
    sys.exit(1)

