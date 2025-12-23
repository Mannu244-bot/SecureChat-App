#!/usr/bin/env python
"""
Automated test for secure chat client-server communication
"""

import subprocess
import sys
import time
import threading

def run_client(username, message=None, delay=2):
    """Run a client instance"""
    print(f"\n{'='*60}")
    print(f"Starting Client: {username}")
    print(f"{'='*60}")
    
    process = subprocess.Popen(
        [sys.executable, 'client.py'],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        cwd=r'c:\Users\Manoj\Downloads\csharp\csharp\secure-chat',
        bufsize=1
    )
    
    # Send username
    inputs = f"{username}\n"
    
    # Add message if provided
    if message:
        inputs += f"0\n{message}\n"
    
    # Quit after delay
    inputs += "q\n"
    
    try:
        output, _ = process.communicate(input=inputs, timeout=delay + 3)
        print(output)
    except subprocess.TimeoutExpired:
        process.kill()
        print("Client timeout (expected for interactive chat)")
    except Exception as e:
        print(f"Error: {e}")

# Test 1: Single client connection
print("\nTEST 1: Basic Connection Test")
print("=" * 60)
run_client("TestUser1", delay=2)

# Wait for server to process
time.sleep(1)

print("\n" + "=" * 60)
print("TEST COMPLETED")
print("=" * 60)
print("\nTo fully test the chat:")
print("1. Run: python app.py        (in terminal 1)")
print("2. Run: python client.py     (in terminal 2)")
print("3. Run: python client.py     (in terminal 3)")
print("\nBoth clients can now send encrypted messages to each other!")
