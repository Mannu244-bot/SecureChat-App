# 🔐 Secure Chat App with End-to-End Encryption (E2EE)

A real-time, private chat application featuring hybrid E2EE (RSA + AES). 

## 🌟 Key Features
- **End-to-End Encryption**: Messages are encrypted/decrypted in the browser. The server never sees plaintext.
- **Hybrid Cryptography**: RSA-2048 for key exchange and AES-256 for message encryption.
- **Double Encryption**: Chat logs are encrypted again on the server side using the Python `cryptography` library.
- **Real-time**: Instant messaging and delivery receipts (✓✓) using WebSockets (SocketIO).
- **Traffic Monitor**: Built-in monitor to visualize encrypted payloads.

## 🏗️ Project Structure
```text
secure-chat/
├── app.py                # Flask Server & SocketIO logic
├── check_db.py           # Utility to view encrypted database logs
├── requirements.txt      # List of Python dependencies
├── chat_logs.db          # SQLite database (generated at runtime)
├── static/
│   └── client.js         # Frontend encryption & chat logic
└── templates/
    └── index.html        # Main Chat UI
```

## 🚀 Getting Started

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Run the App
```bash
python app.py
```

### 3. Open in Browser
Visit `http://127.0.0.1:5000` in multiple browser windows or tabs.

## 🛠️ Security Flow
1. **User Joins**: RSA Key Pair (2048-bit) is generated in the browser.
2. **Key Share**: Your Public Key is shared; your Private Key stays on your device.
3. **Sending**: A unique AES-256 key is generated for each message. The message is encrypted with AES, and the AES key is encrypted with the recipient's RSA Public Key.
4. **Receiving**: The recipient decrypts the AES key with their RSA Private Key, then decrypts the message.
5. **Logged**: The server logs the encrypted blob and applies an additional layer of Fernet encryption.

## 📦 Dependencies
- `Flask`: Web framework.
- `Flask-SocketIO`: WebSocket support.
- `cryptography`: Server-side encryption for logs.
- `eventlet`: High-performance networking for SocketIO.
