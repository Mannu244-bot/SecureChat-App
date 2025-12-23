#!/usr/bin/env python
"""Test script to run client in test mode"""

import subprocess
import sys

# Run client with username
process = subprocess.Popen(
    [sys.executable, 'client.py'],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    text=True,
    cwd=r'c:\Users\Manoj\Downloads\csharp\csharp\secure-chat'
)

# Send username
output, error = process.communicate(input='TestUser\nq\n', timeout=10)

print("=== CLIENT OUTPUT ===")
print(output)
if error:
    print("=== CLIENT ERRORS ===")
    print(error)
