#!/usr/bin/env python
"""Simple test to verify client can connect"""

import socketio
import time

print("Testing Socket.IO connection to http://127.0.0.1:5000")

sio = socketio.Client()

@sio.on('connect')
def on_connect():
    print("✓ Successfully connected to server!")
    print(f"  Client ID: {sio.sid}")

@sio.on('disconnect')
def on_disconnect():
    print("✓ Disconnected from server")

try:
    sio.connect('http://127.0.0.1:5000', 
                transports=['websocket', 'polling'],
                wait_timeout=5)
    time.sleep(1)
    sio.disconnect()
    print("\n✓ CONNECTION TEST PASSED")
except Exception as e:
    print(f"✗ CONNECTION TEST FAILED: {e}")
    import traceback
    traceback.print_exc()
