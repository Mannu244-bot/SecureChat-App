import socketio
import base64
import json
import threading
import time
import traceback
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.backends import default_backend

# --- Cryptography Helpers (E2EE) ---

def generate_key_pair():
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048,
        backend=default_backend()
    )
    public_key = private_key.public_key()
    return private_key, public_key

def export_public_key(public_key):
    pem = public_key.public_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    )
    return base64.b64encode(pem).decode('utf-8')

def import_public_key(der_b64):
    der = base64.b64decode(der_b64)
    return serialization.load_der_public_key(der, backend=default_backend())

def encrypt_message(plaintext, recipient_public_key):
    # 1. Generate a random AES-GCM key
    aes_key = AESGCM.generate_key(bit_length=256)
    aesgcm = AESGCM(aes_key)
    
    # 2. Encrypt the plaintext with AES-GCM
    iv = AESGCM.generate_key(bit_length=96) # 12 bytes = 96 bits
    ciphertext = aesgcm.encrypt(iv, plaintext.encode('utf-8'), None)
    
    # 3. Encrypt the AES key with RSA-OAEP
    encrypted_aes_key = recipient_public_key.encrypt(
        aes_key,
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None
        )
    )
    
    return {
        "encrypted_message": base64.b64encode(ciphertext).decode('utf-8'),
        "encrypted_aes_key": base64.b64encode(encrypted_aes_key).decode('utf-8'),
        "iv": base64.b64encode(iv).decode('utf-8')
    }

def decrypt_message(data, private_key):
    try:
        # 1. Decrypt the AES key using our RSA private key
        encrypted_aes_key = base64.b64decode(data['encrypted_aes_key'])
        aes_key = private_key.decrypt(
            encrypted_aes_key,
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None
            )
        )
        
        # 2. Decrypt the message using AES-GCM
        ciphertext = base64.b64decode(data['encrypted_message'])
        iv = base64.b64decode(data['iv'])
        aesgcm = AESGCM(aes_key)
        
        decrypted_bytes = aesgcm.decrypt(iv, ciphertext, None)
        return decrypted_bytes.decode('utf-8')
    except Exception as e:
        print(f"\n[Decryption Error]: {e}")
        return "[Decryption Error: Key mismatch or tampered data]"

# --- App Logic ---

sio = socketio.Client()
private_key, public_key = generate_key_pair()
public_key_str = export_public_key(public_key)

users_map = {} # sid -> { username, cryptoKey }
my_username = ""
selected_recipient_sid = None

@sio.on('connect')
def on_connect():
    print(f"Connected to server as {my_username}")
    sio.emit('join', {
        'username': my_username,
        'public_key': public_key_str
    })

@sio.on('current_users')
def on_current_users(users_list):
    global users_map
    for user in users_list:
        user['cryptoKey'] = import_public_key(user['public_key'])
        users_map[user['sid']] = user
    print_users()

@sio.on('user_joined')
def on_user_joined(user):
    if user['sid'] == sio.sid: return
    user['cryptoKey'] = import_public_key(user['public_key'])
    users_map[user['sid']] = user
    print(f"\n[SYSTEM]: {user['username']} joined.")
    print_users()

@sio.on('user_left')
def on_user_left(data):
    sid = data['sid']
    if sid in users_map:
        user = users_map.pop(sid)
        print(f"\n[SYSTEM]: {user['username']} left.")
        global selected_recipient_sid
        if selected_recipient_sid == sid:
            selected_recipient_sid = None
            print("Recipient left. Please select a new one.")
    print_users()

@sio.on('receive_encrypted_message')
def on_receive(data):
    decrypted_text = decrypt_message(data, private_key)
    sender = data.get('sender_username', 'Unknown')
    print(f"\n[{sender}]: {decrypted_text}")
    print(f"(RAW Server View: {data['encrypted_message'][:40]}...)")
    
    # Send delivery receipt
    sio.emit('message_delivered', {
        'sender_sid': data['sender_sid'],
        'message_id': data['message_id']
    })

@sio.on('message_status_update')
def on_status(data):
    if data['status'] == 'delivered':
        print(f"\n[STATUS]: Message {data['message_id']} delivered ✓✓")

def print_users():
    print("\n--- Online Users ---")
    for i, (sid, user) in enumerate(users_map.items()):
        print(f"[{i}] {user['username']} ({sid})")
    print("--------------------\n")

def chat_loop():
    global selected_recipient_sid
    while True:
        if not selected_recipient_sid:
            try:
                choice = input("Enter user index to chat (or 'q' to quit): ")
                if choice.lower() == 'q':
                    print("Disconnecting...")
                    sio.disconnect()
                    break
                idx = int(choice)
                sio_ids = list(users_map.keys())
                if idx < 0 or idx >= len(sio_ids):
                    print(f"Invalid index. Please enter a number between 0 and {len(sio_ids)-1}")
                    continue
                selected_recipient_sid = sio_ids[idx]
                print(f"\nChatting with {users_map[selected_recipient_sid]['username']}")
                print("Type '/back' to switch users or 'q' in user selection to quit.\n")
            except ValueError:
                print("Invalid input. Please enter a valid number or 'q' to quit.")
                continue
            except IndexError:
                print("Invalid index. Please select from the available users.")
                continue
            except Exception as e:
                print(f"Error selecting user: {e}")
                continue
        
        try:
            msg = input(f"You ({my_username}) > ")
            if msg.lower() == '/back':
                selected_recipient_sid = None
                print("Switched back to user selection.\n")
                continue
            
            if not msg.strip():
                print("Cannot send empty message.")
                continue
            
            if selected_recipient_sid and selected_recipient_sid in users_map:
                recipient = users_map[selected_recipient_sid]
                encrypted_data = encrypt_message(msg, recipient['cryptoKey'])
                
                payload = {
                    'message_id': f"cli_{int(threading.current_thread().ident)}_{int(time.time()*1000)}",
                    'recipient_sid': selected_recipient_sid,
                    'recipient_username': recipient['username'],
                    'sender_username': my_username,
                    **encrypted_data
                }
                sio.emit('send_encrypted_message', payload)
            else:
                print("Error: Recipient no longer available. Switching to user selection.")
                selected_recipient_sid = None
        except Exception as e:
            print(f"Error sending message: {e}")
            continue

if __name__ == '__main__':
    print("=" * 60)
    print("SECURE CHAT CLIENT")
    print("=" * 60)
    print("\nEncryption: End-to-End with RSA-OAEP + AES-GCM")
    print("Server Storage: Doubly Encrypted (Fernet + E2EE)\n")
    
    my_username = input("Enter your username: ").strip()
    
    if not my_username:
        print("ERROR: Username cannot be empty!")
        exit(1)
    
    try:
        print(f"\nAttempting to connect to server as '{my_username}'...")
        sio.connect('http://127.0.0.1:5000', 
                   transports=['websocket', 'polling'],
                   wait_timeout=10)
        print("[SUCCESS] Connected! Waiting for user list...\n")
        chat_loop()
    except socketio.exceptions.ConnectionError as e:
        print(f"\n[ERROR] Connection Error: Failed to connect to server at http://127.0.0.1:5000")
        print(f"  Details: {e}")
        print("\nPlease make sure:")
        print("  1. The server (app.py) is running")
        print("  2. The server is accessible at http://127.0.0.1:5000")
        print("  3. No firewall is blocking port 5000")
    except Exception as e:
        print(f"\n[ERROR] Unexpected Error: {e}")
        traceback.print_exc()
        import traceback
        traceback.print_exc()
