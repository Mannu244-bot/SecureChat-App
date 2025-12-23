# Secure Chat Application

A Python-based end-to-end encrypted chat application using Flask-SocketIO, RSA-OAEP, and AES-GCM encryption.

## Features

✓ **End-to-End Encryption (E2EE)**: All messages encrypted with RSA-OAEP + AES-GCM
✓ **Server-Side Logging**: Messages stored with double encryption (Fernet + E2EE)
✓ **Real-time Communication**: WebSocket/Polling with Flask-SocketIO
✓ **User Management**: Online user list with real-time updates
✓ **Message Delivery Status**: Delivery confirmation receipts
✓ **Secure Key Exchange**: RSA public key distribution

## Architecture

### Encryption Scheme

1. **End-to-End Encryption (Client-Side)**:
   - RSA-2048 key pair generated per client
   - Message encrypted with AES-256-GCM
   - AES key encrypted with recipient's RSA public key
   - Only recipient can decrypt with their private RSA key

2. **Server-Side Storage**:
   - Messages encrypted again with Fernet (symmetric encryption)
   - Server cannot read message contents
   - Double encryption for maximum security

### Components

```
secure-chat/
├── app.py              # Flask-SocketIO server
├── client.py           # Command-line chat client
├── check_db.py         # Database inspection utility
├── static/
│   └── client.js       # Web client (optional)
├── templates/
│   └── index.html      # Web interface (optional)
├── requirements.txt    # Python dependencies
└── chat_logs.db        # Encrypted message database
```

## Installation

### Prerequisites
- Python 3.7+
- pip

### Step 1: Install Dependencies

```bash
pip install -r requirements.txt
```

**Required packages**:
- flask
- flask-socketio
- cryptography
- eventlet
- python-socketio[client]

## Running the Application

### Terminal 1: Start the Server

```bash
python app.py
```

Expected output:
```
============================================================
SECURE CHAT SERVER STARTING
============================================================
Server: Flask-SocketIO
Encryption: RSA-OAEP + AES-GCM (E2EE)
Database: Fernet-encrypted SQLite
============================================================

Listening on http://127.0.0.1:5000

 * Debugger is active!
 * Debugger PIN: 131-713-292
(PID) wsgi starting up on http://127.0.0.1:5000
```

### Terminal 2: Start Client 1

```bash
python client.py
```

You'll be prompted:
```
============================================================
SECURE CHAT CLIENT
============================================================

Encryption: End-to-End with RSA-OAEP + AES-GCM
Server Storage: Doubly Encrypted (Fernet + E2EE)

Enter your username: Alice
```

### Terminal 3: Start Client 2

```bash
python client.py
Enter your username: Bob
```

## Usage

### Client Commands

Once connected, you'll see the online user list:

```
--- Online Users ---
[0] Alice (sid-1234)
[1] Bob (sid-5678)
--------------------

Enter user index to chat (or 'q' to quit): 0
Chatting with Alice
```

### Sending Messages

```
You (Bob) > Hello Alice!
```

### Switching Users

Type `/back` to return to the user selection menu:

```
You (Bob) > /back
Switched back to user selection.
```

### Quitting

Type `q` at the user selection prompt:

```
Enter user index to chat (or 'q' to quit): q
Disconnecting...
```

## Technical Details

### RSA-OAEP Encryption

- **Key Size**: 2048 bits
- **Padding**: OAEP with SHA-256
- **Purpose**: Encrypting AES session keys

### AES-256-GCM Encryption

- **Key Size**: 256 bits (randomly generated per message)
- **IV Size**: 96 bits (12 bytes)
- **Purpose**: Encrypting actual message content
- **Advantage**: Provides both confidentiality and authenticity

### Server-Side Encryption (Fernet)

- **Algorithm**: AES-128-CBC + HMAC-SHA256
- **Key**: Generated on server startup
- **Purpose**: Additional encryption layer for stored messages

## Message Flow

```
Client A                          Server                        Client B
   |                               |                               |
   | Generate RSA key pair         |                               |
   | Export public key             |                               |
   |-------- join + pubkey ------->|                               |
   |                               | Broadcast user_joined        |
   |                               |<--- current_users + pubkey ---|
   | (import Client B pubkey)      |                               |
   |                               |                               | Generate RSA key pair
   | Encrypt msg with B's pubkey   |                               | (import Client A pubkey)
   |--- send_encrypted_message --->|                               |
   |                               | Log (double encrypt)          |
   |                               | Decrypt outer layer          |
   |                               |--- receive_encrypted_msg --->|
   |                               |                               | Decrypt with private key
   |                               |                               | Display plaintext
   |<--- message_delivered --------|<--- message_delivered --------|
```

## Security Considerations

✓ **Encryption**: Messages encrypted end-to-end with RSA-OAEP + AES-GCM
✓ **Server-Side**: Messages stored with additional Fernet encryption
✓ **Key Exchange**: Secure public key distribution via SocketIO
✓ **No Key Storage**: Private keys never sent to server

⚠ **Development Mode**:
- Using Flask debug mode (change `debug=False` for production)
- Using insecure SECRET_KEY (set environment variable in production)
- No authentication/authorization (add as needed)

## Inspecting Database

To view encrypted chat history:

```bash
python check_db.py
```

**Note**: You'll see encrypted payloads. The application handles decryption internally.

## Troubleshooting

### Connection Refused
- Make sure server is running: `python app.py`
- Check port 5000 is not in use: `netstat -ano | findstr :5000`

### Import Errors
- Reinstall dependencies: `pip install --upgrade -r requirements.txt`
- Verify Python version: `python --version` (should be 3.7+)

### Decryption Errors
- Client receiving old messages from different key pair
- Key mismatch between sender/recipient
- Database corruption (delete chat_logs.db and restart)

## Extending the Application

### Add Web Interface
- `static/client.js` - JavaScript Socket.IO client
- `templates/index.html` - Web UI
- Access via browser: http://127.0.0.1:5000

### Add Authentication
- Implement user registration/login
- Store credentials securely
- Use session tokens with SocketIO

### Add File Transfer
- Encrypt files before transmission
- Implement chunked transfer
- Track file transfer progress

### Add Group Chat
- Extend message routing to multiple recipients
- Implement group encryption key management
- Add group creation/management

## Performance Notes

- AES-GCM is fast for large messages
- RSA-2048 is slower (used only for key encryption)
- Database queries use indexed username fields
- Recommended for small-medium deployments

## License

MIT License - Feel free to use and modify

## Support

For issues or questions, refer to:
- [Flask-SocketIO Documentation](https://flask-socketio.readthedocs.io/)
- [Cryptography Library](https://cryptography.io/)
- [OWASP Encryption Cheat Sheet](https://cheatsheetseries.owasp.org/)
