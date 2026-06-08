# This is a separate backend for the chat system
# It works alongside the Streamlit prediction app

from flask import Flask, request, jsonify, render_template, redirect
from flask_cors import CORS
import sqlite3
from datetime import datetime

app = Flask(__name__, template_folder='templates')
CORS(app)  # Enable cross-origin requests
DB_PATH = 'app.db'

# create chat room model with user_id and doctor_id using sqlite
# fields: id (auto), user_id (int), doctor_id (int), created_at (timestamp)
def init_chat_db():
    """Initialize chat tables"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Create chat_rooms table
    c.execute('''
        CREATE TABLE IF NOT EXISTS chat_rooms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            user_email TEXT,
            doctor_id INTEGER,
            doctor_email TEXT,
            created_at TEXT,
            FOREIGN KEY(user_email) REFERENCES users(email),
            FOREIGN KEY(doctor_email) REFERENCES users(email)
        )
    ''')
    
    # create messages model linked to chat_rooms
    # fields: id, room_id, sender_id, message, timestamp
    c.execute('''
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_id INTEGER,
            sender_email TEXT,
            sender_role TEXT,
            message TEXT,
            timestamp TEXT,
            FOREIGN KEY(room_id) REFERENCES chat_rooms(id),
            FOREIGN KEY(sender_email) REFERENCES users(email)
        )
    ''')
    
    conn.commit()
    conn.close()

init_chat_db()

# ═══════════════════════════════════════════════════════════════════
# API ENDPOINTS
# ═══════════════════════════════════════════════════════════════════

# create function to fetch all users where role is doctor and return as json
@app.route('/api/doctors', methods=['GET'])
def get_doctors():
    """Fetch all doctors"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT id, name, email FROM users WHERE role = 'Doctor'")
    doctors = c.fetchall()
    conn.close()
    
    return jsonify([{
        'id': d[0],
        'name': d[1],
        'email': d[2]
    } for d in doctors])


# create function to check if chat room exists between user_id and doctor_id
# if not create new chat room and return room_id
@app.route('/api/chat-room', methods=['POST'])
def create_or_get_chat_room():
    """Create or get existing chat room"""
    data = request.json
    user_email = data.get('user_email')
    doctor_email = data.get('doctor_email')
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Check if room exists
    c.execute("""SELECT id FROM chat_rooms 
                 WHERE user_email = ? AND doctor_email = ?""", 
              (user_email, doctor_email))
    room = c.fetchone()
    
    if room:
        conn.close()
        return jsonify({'room_id': room[0]})
    
    # Create new room
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute("""INSERT INTO chat_rooms (user_email, doctor_email, created_at)
                 VALUES (?, ?, ?)""", (user_email, doctor_email, timestamp))
    conn.commit()
    room_id = c.lastrowid
    conn.close()
    
    return jsonify({'room_id': room_id})


# create API to insert message into messages table with room_id, sender_id, message
@app.route('/api/message', methods=['POST'])
def send_message():
    """Send a message to chat room"""
    data = request.json
    room_id = data.get('room_id')
    sender_email = data.get('sender_email')
    sender_role = data.get('sender_role')
    message = data.get('message')
    
    if not all([room_id, sender_email, message]):
        return jsonify({'error': 'Missing fields'}), 400
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    c.execute("""INSERT INTO messages (room_id, sender_email, sender_role, message, timestamp)
                 VALUES (?, ?, ?, ?, ?)""", 
              (room_id, sender_email, sender_role, message, timestamp))
    conn.commit()
    conn.close()
    
    return jsonify({'status': 'success'})


# create API to fetch all messages for a given room_id ordered by timestamp
@app.route('/api/messages/<int:room_id>', methods=['GET'])
def get_messages(room_id):
    """Fetch all messages for a chat room"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""SELECT id, sender_email, sender_role, message, timestamp FROM messages
                 WHERE room_id = ?
                 ORDER BY timestamp ASC""", (room_id,))
    messages = c.fetchall()
    conn.close()
    
    return jsonify([{
        'id': m[0],
        'sender_email': m[1],
        'sender_role': m[2],
        'message': m[3],
        'timestamp': m[4]
    } for m in messages])


# ═══════════════════════════════════════════════════════════════════
# HTML ROUTES
# ═══════════════════════════════════════════════════════════════════

@app.route('/', methods=['GET'])
def home():
    """Redirect to doctors page"""
    return redirect('/doctors')


@app.route('/doctors', methods=['GET'])
def doctors_page():
    """Render doctor list page"""
    return render_template('doctor_list.html')


@app.route('/chat/<int:room_id>', methods=['GET'])
def chat_page(room_id):
    """Render chat page for a specific room"""
    return render_template('chat.html')


# ═══════════════════════════════════════════════════════════════════
# START FLASK APP
# ═══════════════════════════════════════════════════════════════════

if __name__ == '__main__':
    app.run(debug=True, port=5000)


