const socket = io();

let myKeys = null;
let myPublicKeyStr = null;
let myUsername = null;
let usersMap = {}; // sid -> { username, publicKey }
let selectedRecipientSid = null;

// UI Elements
const setupScreen = document.getElementById('setup-screen');
const chatContainer = document.getElementById('chat-container');
const usernameInput = document.getElementById('username-input');
const joinBtn = document.getElementById('join-btn');
const setupStatus = document.getElementById('setup-status');
const userList = document.getElementById('user-list');
const messagesDiv = document.getElementById('messages');
const msgInput = document.getElementById('msg-input');
const sendBtn = document.getElementById('send-btn');
const trafficLog = document.getElementById('traffic-log');
const chatWithUserLabel = document.getElementById('chat-with-user');
const emptyState = document.getElementById('empty-state');
const inputContainer = document.getElementById('input-container');
const encryptionBadge = document.getElementById('encryption-badge');
const myAvatar = document.getElementById('my-avatar');
const myUsernameDisplay = document.getElementById('my-username-display');

// --- Cryptography Helpers ---

async function generateKeyPair() {
    setupStatus.innerText = "Generating 2048-bit RSA keys...";
    const pair = await window.crypto.subtle.generateKey(
        {
            name: "RSA-OAEP",
            modulusLength: 2048,
            publicExponent: new Uint8Array([1, 0, 1]),
            hash: "SHA-256",
        },
        true,
        ["encrypt", "decrypt"]
    );
    return pair;
}

// Persist keys to LocalStorage (as JWK)
async function saveKeysToStorage(pair, username) {
    const publicKeyJWK = await window.crypto.subtle.exportKey("jwk", pair.publicKey);
    const privateKeyJWK = await window.crypto.subtle.exportKey("jwk", pair.privateKey);
    localStorage.setItem('sm_username', username);
    localStorage.setItem('sm_public_key', JSON.stringify(publicKeyJWK));
    localStorage.setItem('sm_private_key', JSON.stringify(privateKeyJWK));
}

async function loadKeysFromStorage() {
    const username = localStorage.getItem('sm_username');
    const pubJWK = localStorage.getItem('sm_public_key');
    const privJWK = localStorage.getItem('sm_private_key');

    if (!username || !pubJWK || !privJWK) return null;

    setupStatus.innerText = "Restoring secure session...";

    const publicKey = await window.crypto.subtle.importKey(
        "jwk", JSON.parse(pubJWK),
        { name: "RSA-OAEP", hash: "SHA-256" },
        true, ["encrypt"]
    );
    const privateKey = await window.crypto.subtle.importKey(
        "jwk", JSON.parse(privJWK),
        { name: "RSA-OAEP", hash: "SHA-256" },
        true, ["decrypt"]
    );

    return { username, keys: { publicKey, privateKey } };
}

async function exportPublicKey(key) {
    const exported = await window.crypto.subtle.exportKey("spki", key);
    return btoa(String.fromCharCode(...new Uint8Array(exported)));
}

async function importPublicKey(pem) {
    const binary = atob(pem);
    const bytes = new Uint8Array(binary.length);
    for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
    return await window.crypto.subtle.importKey(
        "spki",
        bytes.buffer,
        { name: "RSA-OAEP", hash: "SHA-256" },
        true,
        ["encrypt"]
    );
}

async function encryptMessage(plaintext, recipientPublicKey) {
    const aesKey = await window.crypto.subtle.generateKey(
        { name: "AES-GCM", length: 256 },
        true,
        ["encrypt", "decrypt"]
    );

    const iv = window.crypto.getRandomValues(new Uint8Array(12));
    const encodedMessage = new TextEncoder().encode(plaintext);
    const encryptedMessageBuffer = await window.crypto.subtle.encrypt(
        { name: "AES-GCM", iv: iv },
        aesKey,
        encodedMessage
    );

    const exportedAesKey = await window.crypto.subtle.exportKey("raw", aesKey);
    const encryptedAesKeyBuffer = await window.crypto.subtle.encrypt(
        { name: "RSA-OAEP" },
        recipientPublicKey,
        exportedAesKey
    );

    return {
        encrypted_message: arrayBufferToBase64(encryptedMessageBuffer),
        encrypted_aes_key: arrayBufferToBase64(encryptedAesKeyBuffer),
        iv: arrayBufferToBase64(iv)
    };
}

async function decryptMessage(data, privateKey) {
    try {
        const encryptedAesKey = base64ToArrayBuffer(data.encrypted_aes_key);
        const aesKeyBuffer = await window.crypto.subtle.decrypt(
            { name: "RSA-OAEP" },
            privateKey,
            encryptedAesKey
        );

        const aesKey = await window.crypto.subtle.importKey(
            "raw",
            aesKeyBuffer,
            { name: "AES-GCM" },
            true,
            ["decrypt"]
        );

        const encryptedMessage = base64ToArrayBuffer(data.encrypted_message);
        const iv = base64ToArrayBuffer(data.iv);
        const decryptedBuffer = await window.crypto.subtle.decrypt(
            { name: "AES-GCM", iv: iv },
            aesKey,
            encryptedMessage
        );

        return new TextDecoder().decode(decryptedBuffer);
    } catch (e) {
        console.error("Decryption failed:", e);
        return "[Decryption Error: Key mismatch or tampered data]";
    }
}

function arrayBufferToBase64(buffer) {
    let binary = '';
    let bytes = new Uint8Array(buffer);
    for (let i = 0; i < bytes.byteLength; i++) binary += String.fromCharCode(bytes[i]);
    return btoa(binary);
}

function base64ToArrayBuffer(base64) {
    let binary = atob(base64);
    let bytes = new Uint8Array(binary.length);
    for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
    return bytes.buffer;
}

// --- App Logic ---

joinBtn.addEventListener('click', async () => {
    myUsername = usernameInput.value.trim();
    if (!myUsername) return alert("Please enter a name");

    joinBtn.disabled = true;
    myKeys = await generateKeyPair();
    myPublicKeyStr = await exportPublicKey(myKeys.publicKey);

    // Save for persistence
    await saveKeysToStorage(myKeys, myUsername);

    enterApp();
});

async function enterApp() {
    myAvatar.innerText = myUsername[0].toUpperCase();
    myUsernameDisplay.innerText = myUsername;

    setupScreen.style.opacity = '0';
    setTimeout(() => {
        setupScreen.style.display = 'none';
        chatContainer.style.display = 'grid';
        setTimeout(() => chatContainer.style.opacity = '1', 50);
    }, 500);

    socket.emit('join', {
        username: myUsername,
        public_key: myPublicKeyStr
    });

    // Fetch history from server
    socket.emit('fetch_history', { username: myUsername });
}

// Auto-login on load
window.addEventListener('load', async () => {
    const saved = await loadKeysFromStorage();
    if (saved) {
        myUsername = saved.username;
        myKeys = saved.keys;
        myPublicKeyStr = await exportPublicKey(myKeys.publicKey);
        enterApp();
    }
});

socket.on('history_loaded', async (history) => {
    messagesDiv.innerHTML = ''; // Clear and load history
    for (let msg of history) {
        const decryptedText = await decryptMessage(msg, myKeys.privateKey);
        const type = msg.sender_username === myUsername ? 'sent' : 'received';
        addMessage(msg.sender_username, decryptedText, type, msg.message_id, true);
    }
    addSystemLog("Secure history restored.");
});

socket.on('current_users', async (usersList) => {
    for (let user of usersList) {
        if (user.sid === socket.id) continue;
        const cryptoKey = await importPublicKey(user.public_key);
        usersMap[user.sid] = { ...user, cryptoKey };
    }
    renderUserList();
});

socket.on('user_joined', async (user) => {
    if (user.sid === socket.id) return;
    const cryptoKey = await importPublicKey(user.public_key);
    usersMap[user.sid] = { ...user, cryptoKey };
    renderUserList();
    addSystemLog(`${user.username} joined the network.`);
});

socket.on('user_left', (data) => {
    delete usersMap[data.sid];
    if (selectedRecipientSid === data.sid) {
        selectedRecipientSid = null;
        selectedRecipientUsername = null; // Clear selected recipient username
        chatWithUserLabel.innerText = "Select a Contact";
        encryptionBadge.style.display = 'none';
        emptyState.style.display = 'flex';
        messagesDiv.style.display = 'none';
        inputContainer.style.display = 'none';
    }
    renderUserList();
    addSystemLog(`${data.username} left.`);
});

function renderUserList() {
    userList.innerHTML = '';
    Object.keys(usersMap).forEach(sid => {
        const user = usersMap[sid];
        const div = document.createElement('div');
        div.className = `contact-card ${selectedRecipientSid === sid ? 'active' : ''}`;
        div.innerHTML = `
            <div class="avatar" style="width: 32px; height: 32px; font-size: 0.8rem; background: #334155;">${user.username[0].toUpperCase()}</div>
            <div style="font-size: 0.9rem; font-weight: 500;">${user.username}</div>
        `;
        div.onclick = () => {
            selectedRecipientSid = sid;
            selectedRecipientUsername = user.username; // NEW
            chatWithUserLabel.innerText = user.username;
            encryptionBadge.style.display = 'inline-block';
            emptyState.style.display = 'none';
            messagesDiv.style.display = 'flex';
            inputContainer.style.display = 'flex';
            renderUserList();
            msgInput.focus();
        };
        userList.appendChild(div);
    });
}

sendBtn.addEventListener('click', sendMessage);
msgInput.addEventListener('keypress', (e) => { if (e.key === 'Enter') sendMessage(); });

async function sendMessage() {
    const text = msgInput.value.trim();
    if (!text || !selectedRecipientSid) return;

    const recipient = usersMap[selectedRecipientSid];
    if (!recipient) return;

    const encryptedData = await encryptMessage(text, recipient.cryptoKey);
    const msgId = 'msg_' + Date.now();

    const payload = {
        message_id: msgId,
        recipient_sid: selectedRecipientSid,
        recipient_username: recipient.username, // NEW
        sender_username: myUsername,
        ...encryptedData
    };

    addTrafficLog('OUTGOING', payload);
    socket.emit('send_encrypted_message', payload);
    addMessage(myUsername, text, 'sent', msgId);
    msgInput.value = '';
}

socket.on('receive_encrypted_message', async (data) => {
    addTrafficLog('INCOMING', data);
    const decryptedText = await decryptMessage(data, myKeys.privateKey);
    addMessage(data.sender_username, decryptedText, 'received', data.message_id);

    socket.emit('message_delivered', {
        sender_sid: data.sender_sid,
        message_id: data.message_id
    });
});

socket.on('message_status_update', (data) => {
    const msgElement = document.getElementById(data.message_id);
    if (msgElement) {
        const statusSpan = msgElement.querySelector('.status-indicator');
        if (statusSpan) {
            statusSpan.innerHTML = ' ✓✓';
            statusSpan.style.color = '#34d399';
        }
    }
});

function addMessage(sender, text, type, msgId, isHistory = false) {
    const row = document.createElement('div');
    row.className = `message-row ${type}`;
    row.id = msgId;
    row.innerHTML = `
        <div class="bubble">${text}</div>
        <div class="msg-meta">
            ${sender} ${type === 'sent' ? '<span class="status-indicator">' + (isHistory ? ' ✓✓' : ' ✓') + '</span>' : ''}
        </div>
    `;
    messagesDiv.appendChild(row);
    messagesDiv.scrollTop = messagesDiv.scrollHeight;
}

function addSystemLog(msg) {
    const div = document.createElement('div');
    div.style.textAlign = 'center';
    div.style.color = '#64748b';
    div.style.fontSize = '0.75rem';
    div.style.margin = '1rem 0';
    div.innerText = msg;
    messagesDiv.appendChild(div);
}

function addTrafficLog(direction, data) {
    const div = document.createElement('div');
    div.className = 'log-item';
    div.innerHTML = `
        <div class="log-direction">[${direction}] Packet</div>
        <div style="color: #94a3b8;">Bytes: ${data.encrypted_message.length}</div>
        <div class="log-blob">${data.encrypted_message.substring(0, 48)}...</div>
    `;
    trafficLog.prepend(div);
}
