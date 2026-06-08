# 🎯 QUICK START REFERENCE

## Files Created ✅

```
✅ chat_app.py              - Flask backend (models + APIs)
✅ templates/doctor_list.html  - Doctor selection UI
✅ templates/chat.html      - Chat interface UI
✅ app2.py (updated)        - Added chat buttons to Streamlit
✅ requirements_chat.txt    - Flask dependencies
✅ START_CHAT_SYSTEM.md     - Full setup guide
```

---

## 🚀 QUICK COMMANDS

### Install & Run (Copy-Paste)

**Terminal 1 - Start Flask:**
```bash
cd /home/yash/25CSEC10/code && flask run
# OR
cd /home/yash/25CSEC10/code && python chat_app.py
```

**Terminal 2 - Start Streamlit:**
```bash
cd /home/yash/25CSEC10/code && streamlit run app2.py
```

---

## 🧪 TEST ACCOUNTS

```
Admin:           admin@gmail.com / (any password)
Doctor:          doctor@gmail.com / (any password)
Patient:         user@example.com / (any password)
```

---

## 📊 Architecture

```
┌─────────────────────────────────────────────────┐
│           Shared SQLite Database (app.db)       │
│  ┌──────────────┐              ┌──────────────┐ │
│  │ users table  │              │ chat_rooms   │ │
│  │ predictions  │              │ messages     │ │
│  └──────────────┘              └──────────────┘ │
└─────────────────────────────────────────────────┘
        ↑                                  ↑
        │                                  │
    Port 8501                          Port 5000
  Streamlit App 🎨        ←→      Flask Chat Backend ⚙️
  (Prediction UI)                   (REST APIs)
  
  Users log in here          Chat happens here
  Then click "Chat"          In separate browser tab
```

---

## 🔄 USER FLOW

### Patient:
1. Login to Streamlit (port 8501)
2. Click "💬 Chat with Doctor" in sidebar
3. Redirects to Flask (port 5000)
4. Select doctor → Opens chat room
5. Real-time messaging

### Doctor:
1. Login to Streamlit (port 8501)
2. Click "💬 View Patient Chats" in sidebar
3. Redirects to Flask (port 5000)
4. See list of patients needing chat
5. Real-time messaging

---

## 📡 API Summary

**GET /api/doctors**
- Returns: Array of all doctors
- Used by: Doctor selection UI

**POST /api/chat-room**
- Input: { user_email, doctor_email }
- Returns: { room_id }
- Creates room if not exists

**POST /api/message**
- Input: { room_id, sender_email, sender_role, message }
- Stores message in DB

**GET /api/messages/<room_id>**
- Returns: Array of messages sorted by timestamp
- Fetched every 2 seconds for real-time updates

---

## 🎨 Tech Stack

| Component | Technology |
|-----------|-----------|
| Prediction | Streamlit + TensorFlow |
| Chat Backend | Flask + SQLite |
| Chat Frontend | HTML5 + CSS3 + JavaScript |
| Database | SQLite (shared) |
| Communication | REST APIs (JSON) |

---

## ✨ Features

- ✅ Real-time messaging (2s poll)
- ✅ Role-based access (Patient/Doctor/Admin)
- ✅ Auto-scroll to latest message
- ✅ Message timestamps
- ✅ Typing indicator animation
- ✅ Responsive mobile UI
- ✅ Session persistence
- ✅ Error handling

---

## 🚨 Common Issues & Fixes

| Issue | Fix |
|-------|-----|
| "Connection refused" | Start Flask first: `python chat_app.py` |
| Port 5000/8501 in use | Kill process: `lsof -i :5000` then `kill -9 <PID>` |
| Messages not loading | Check browser console (F12) + refresh |
| Login not working | Ensure Streamlit session state is active |
| No doctors showing | Create doctor@gmail.com account first |

---

## 📞 Next Steps

1. Test with real accounts
2. Monitor performance with many users
3. Add message read receipts (optional)
4. Add file sharing (optional)
5. Deploy to production server

---

**Everything is ready to go! 🎉**

