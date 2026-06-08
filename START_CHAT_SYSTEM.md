# 🚀 Chat System Setup & Running Guide

## What We Built

✅ **Flask Chat Backend** (`chat_app.py`)
- Doctors list API
- Create/Get chat rooms
- Send & receive messages
- Real-time message fetching

✅ **HTML Chat UI** (templates/)
- Doctor selection page
- Chat interface with typing indicator
- Auto-scroll & message timestamps

✅ **Streamlit Integration** (app2.py)
- "Chat with Doctor" button for patients
- "View Patient Chats" button for doctors

---

## 📋 Installation

### Step 1: Install Flask
```bash
cd /home/yash/25CSEC10/code
pip install flask flask-cors
```

### Step 2: Verify Structure
```
code/
├── app2.py (Streamlit)
├── chat_app.py (Flask Chat Backend)
├── templates/
│   ├── doctor_list.html
│   └── chat.html
└── app.db (SQLite - shared)
```

---

## 🔄 Running Both Apps (2 Terminals)

### Terminal 1: Start Flask Chat Server
```bash
cd /home/yash/25CSEC10/code
python chat_app.py
```

✅ You should see:
```
 * Running on http://127.0.0.1:5000
 * Debug mode: on
```

### Terminal 2: Start Streamlit App
```bash
cd /home/yash/25CSEC10/code
streamlit run app2.py
```

✅ You should see:
```
  You can now view your Streamlit app in your browser.
  Local URL: http://localhost:8501
```

---

## 🧪 Test Flow

### For Patients:
1. Open Streamlit app → Login as patient (any email except admin/doctor)
2. Click **"💬 Chat with Doctor"** in sidebar
3. Select a doctor
4. Start chatting!

### For Doctors:
1. Open Streamlit app → Login as doctor (use: `doctor@gmail.com`)
2. Click **"💬 View Patient Chats"** in sidebar
3. See list of patients
4. Chat with patients

---

## 🗄️ Database Tables Added

```sql
-- Chat Rooms (who's talking to whom)
CREATE TABLE chat_rooms (
    id INTEGER PRIMARY KEY,
    user_email TEXT,
    doctor_email TEXT,
    created_at TEXT
)

-- Messages (conversation history)
CREATE TABLE messages (
    id INTEGER PRIMARY KEY,
    room_id INTEGER,
    sender_email TEXT,
    sender_role TEXT,      -- 'Patient' or 'Doctor'
    message TEXT,
    timestamp TEXT
)
```

---

## 🛠️ API Endpoints (for reference)

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/api/doctors` | Get all doctors |
| POST | `/api/chat-room` | Create/get chat room |
| POST | `/api/message` | Send message |
| GET | `/api/messages/<room_id>` | Fetch messages |
| GET | `/doctors` | Doctor list UI |
| GET | `/chat/<room_id>` | Chat UI |

---

## ⚡ Features

✅ Real-time messaging (fetches every 2 seconds)
✅ Auto-scroll to latest message
✅ Message timestamps
✅ Role-based chat access
✅ ChatRoom matching between patient & doctor
✅ Typing indicator animation
✅ Responsive UI (mobile-friendly)

---

## 🔧 Troubleshooting

### Problem: "Connection refused" / "Failed to connect to Flask"
**Solution:** Make sure `python chat_app.py` is running in Terminal 1

### Problem: "Module 'flask' not found"
**Solution:** 
```bash
pip install flask flask-cors
```

### Problem: Port 5000 already in use
**Solution:**
```bash
# Change port in chat_app.py
app.run(debug=True, port=5001)
```

### Problem: Messages not loading
**Solution:** Refresh browser or check browser console (F12) for errors

---

## 📱 Future Enhancements

- [ ] Message read receipts
- [ ] User online status
- [ ] File/image sharing
- [ ] Message search
- [ ] Chat history export
- [ ] Voice messages
- [ ] End-to-end encryption

---

## ✅ You're All Set!

Run both terminals and enjoy your chat system! 🎉

