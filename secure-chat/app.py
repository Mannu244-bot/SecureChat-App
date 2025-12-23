import sqlite3
import json
import os
from flask import Flask, render_template, request
from flask_socketio import SocketIO, emit
from cryptography.fernet import Fernet

app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret-key-for-session'
socketio = SocketIO(app, cors_allowed_origins="*")

# --- Server-Side Database & Encryption ---
# Generate a key for server-side encryption of logs
# In a real app, this should be stored in an environment variable
LOG_ENCRYPTION_KEY = Fernet.generate_key()
fernet = Fernet(LOG_ENCRYPTION_KEY)

def init_db():
    conn = sqlite3.connect('chat_logs.db')
    c = conn.cursor()
    # Updated table to use usernames instead of transient SIDs
    c.execute('''CREATE TABLE IF NOT EXISTS logs 
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                  sender_username TEXT, 
                  recipient_username TEXT, 
                  encrypted_payload TEXT)''')
    conn.commit()
    conn.close()

init_db()

def save_log(sender_username, recipient_username, payload):
    conn = sqlite3.connect('chat_logs.db')
    c = conn.cursor()
    payload_str = json.dumps(payload)
    doubly_encrypted = fernet.encrypt(payload_str.encode()).decode()
    
    c.execute("INSERT INTO logs (sender_username, recipient_username, encrypted_payload) VALUES (?, ?, ?)",
              (sender_username, recipient_username, doubly_encrypted))
    conn.commit()
    conn.close()

# --- Socket Logic ---
users = {} # sid -> { username, public_key }

@app.route('/')
def index():
    return render_template('index.html')

@socketio.on('join')
def on_join(data):
    username = data.get('username', 'Unknown')
    public_key = data.get('public_key')
    sid = request.sid
    
    if not public_key:
        print(f"ERROR: User {username} joined without public key!")
        return
    
    users[sid] = {'username': username, 'public_key': public_key}
    print(f"✓ User '{username}' ({sid}) joined. Total users: {len(users)}")
    
    emit('user_joined', {
        'username': username, 
        'public_key': public_key, 
        'sid': sid
    }, broadcast=True)
    
    current_users = []
    for user_sid, user_info in users.items():
        if user_sid != sid:
            current_users.append({
                'username': user_info['username'],
                'public_key': user_info['public_key'],
                'sid': user_sid
            })
    
    emit('current_users', current_users)

@socketio.on('fetch_history')
def handle_fetch_history(data):
    username = data.get('username')
    if not username: return
    
    print(f"Fetching history for {username}")
    conn = sqlite3.connect('chat_logs.db')
    c = conn.cursor()
    # Fetch messages where the user is either the sender or the recipient
    c.execute("SELECT encrypted_payload FROM logs WHERE sender_username = ? OR recipient_username = ?", (username, username))
    rows = c.fetchall()
    conn.close()
    
    history = []
    for row in rows:
        try:
            decrypted_json = fernet.decrypt(row[0].encode()).decode()
            history.append(json.loads(decrypted_json))
        except Exception as e:
            print(f"Error decrypting history log: {e}")
            
    emit('history_loaded', history)

@socketio.on('send_encrypted_message')
def handle_encrypted_message(data):
    recipient_sid = data.get('recipient_sid')
    sender_sid = request.sid
    
    recipient_username = data.get('recipient_username')
    sender_username = data.get('sender_username')
    
    if not recipient_username or not sender_username:
        print(f"ERROR: Message missing sender/recipient username")
        return
    
    data['sender_sid'] = sender_sid
    
    print(f"→ Message: {sender_username} → {recipient_username} (Message ID: {data.get('message_id')})")
    
    # Save to database (Double Encrypted)
    save_log(sender_username, recipient_username, data)
    
    if recipient_sid in users:
        emit('receive_encrypted_message', data, room=recipient_sid)
    else:
        # If recipient sid is old (stale after refresh), try to broadcast to the username if they re-joined
        found = False
        for sid, info in users.items():
            if info['username'] == recipient_username and sid != sender_sid:
                emit('receive_encrypted_message', data, room=sid)
                found = True
                break
        if not found:
            print(f"WARNING: Recipient '{recipient_username}' not found online")

@socketio.on('message_delivered')
def handle_delivered(data):
    sender_sid = data.get('sender_sid')
    if sender_sid in users:
        emit('message_status_update', {
            'message_id': data.get('message_id'),
            'status': 'delivered'
        }, room=sender_sid)

@socketio.on('disconnect')
def on_disconnect():
    sid = request.sid
    if sid in users:
        user = users.pop(sid)
        print(f"✗ User '{user['username']}' disconnected. Remaining users: {len(users)}")
        emit('user_left', {'username': user['username'], 'sid': sid}, broadcast=True)

if __name__ == '__main__':
    print("\n" + "=" * 60)
    print("SECURE CHAT SERVER STARTING")
    print("=" * 60)
    print("Server: Flask-SocketIO")
    print("Encryption: RSA-OAEP + AES-GCM (E2EE)")
    print("Database: Fernet-encrypted SQLite")
    print("=" * 60)
    print("\nListening on http://127.0.0.1:5000\n")
    socketio.run(app, debug=True, host='127.0.0.1', port=5000)
