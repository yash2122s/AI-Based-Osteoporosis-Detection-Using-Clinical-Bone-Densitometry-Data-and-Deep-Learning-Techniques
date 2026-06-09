import streamlit as st
import numpy as np
import pandas as pd
import joblib
import os
import sqlite3
import bcrypt
import datetime
import uuid
from PIL import Image
from tensorflow.keras.models import load_model as _load_model
from tensorflow.keras.layers import InputLayer as _InputLayer

# ═══════════════════════════════════════════════════════════════════
# KERAS COMPATIBILITY PATCH
# ═══════════════════════════════════════════════════════════════════
_orig_from_config = _InputLayer.from_config.__func__ if hasattr(_InputLayer.from_config, '__func__') else _InputLayer.from_config

@classmethod
def _patched_from_config(cls, config):
    if 'batch_shape' in config and 'batch_input_shape' not in config:
        config['batch_input_shape'] = config.pop('batch_shape')
    return _orig_from_config(cls, config)

_InputLayer.from_config = _patched_from_config

def load_model(*args, **kwargs):
    """Wrapper that handles Keras 3.x saved models in Keras 2.x"""
    return _load_model(*args, **kwargs)

# Built-in doctors (users table + doctors profile rows)
DEFAULT_DOCTORS = [
    ("Dr. Ayesha Khan", "dr.ayesha@example.com"),
]

DOCTOR_ASSETS_DIR = os.path.join("assets", "doctors")

DEFAULT_DOCTOR_PROFILES = [
    {
        "email": "dr.ayesha@example.com",
        "name": "Dr. Ayesha Khan",
        "specialization": "Rheumatology & Metabolic Bone Disease",
        "experience": "12 years",
        "hospital": "Metro Bone & Joint Institute",
        "phone": "+91 98765 43210",
        "photo": os.path.join("assets", "doctors", "dr_ayesha_photo.png"),
        "certificate": os.path.join("assets", "doctors", "dr_ayesha_cert.png"),
        "license_no": "MCI-RH-2012-44102",
    },
]

# ═══════════════════════════════════════════════════════════════════
# DATABASE INITIALIZATION
# ═══════════════════════════════════════════════════════════════════
def init_db():
    """Initialize SQLite database with users and predictions tables"""
    conn = sqlite3.connect('app.db')
    c = conn.cursor()
    
    # Create USERS table with role and last_login
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            email TEXT UNIQUE,
            password TEXT,
            role TEXT DEFAULT 'Patient',
            last_login TEXT
        )
    ''')
    
    # Add columns if they don't exist (backward compatibility)
    try:
        c.execute("ALTER TABLE users ADD COLUMN role TEXT DEFAULT 'Patient'")
    except sqlite3.OperationalError:
        pass
    
    try:
        c.execute("ALTER TABLE users ADD COLUMN last_login TEXT")
    except sqlite3.OperationalError:
        pass
    
    # Create PREDICTIONS table
    c.execute('''
        CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_email TEXT,
            result TEXT,
            probability REAL,
            model_used TEXT,
            created_at TEXT,
            FOREIGN KEY(user_email) REFERENCES users(email)
        )
    ''')
    
    # Create CHAT MESSAGES table
    c.execute('''
        CREATE TABLE IF NOT EXISTS chat_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sender_email TEXT,
            receiver_email TEXT,
            message TEXT,
            message_type TEXT,
            created_at TEXT,
            FOREIGN KEY(sender_email) REFERENCES users(email),
            FOREIGN KEY(receiver_email) REFERENCES users(email)
        )
    ''')

    # DOCTORS profile table (photo & certificate = file paths)
    c.execute('''
        CREATE TABLE IF NOT EXISTS doctors (
            doctor_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            specialization TEXT,
            experience TEXT,
            hospital TEXT,
            phone TEXT,
            email TEXT UNIQUE NOT NULL,
            photo TEXT,
            certificate TEXT,
            license_no TEXT
        )
    ''')

    os.makedirs(DOCTOR_ASSETS_DIR, exist_ok=True)
    os.makedirs(os.path.join(DOCTOR_ASSETS_DIR, "photos"), exist_ok=True)
    os.makedirs(os.path.join(DOCTOR_ASSETS_DIR, "certificates"), exist_ok=True)

    # Insert default built-in doctors if not already present
    for doc_name, doc_email in DEFAULT_DOCTORS:
        c.execute("SELECT 1 FROM users WHERE email = ?", (doc_email.lower(),))
        if c.fetchone() is None:
            default_password = bcrypt.hashpw("doctor123".encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
            c.execute('''INSERT INTO users (name, email, password, role, last_login)
                         VALUES (?, ?, ?, 'Doctor', ?)''',
                      (doc_name, doc_email.lower(), default_password, None))

    # Seed / update doctor profiles
    for prof in DEFAULT_DOCTOR_PROFILES:
        em = prof["email"].lower().strip()
        c.execute("SELECT doctor_id FROM doctors WHERE LOWER(email) = ?", (em,))
        row = c.fetchone()
        if row:
            c.execute(
                """UPDATE doctors SET name=?, specialization=?, experience=?, hospital=?,
                   phone=?, photo=?, certificate=?, license_no=? WHERE LOWER(email)=?""",
                (
                    prof["name"],
                    prof["specialization"],
                    prof["experience"],
                    prof["hospital"],
                    prof["phone"],
                    prof["photo"],
                    prof["certificate"],
                    prof["license_no"],
                    em,
                ),
            )
        else:
            c.execute(
                """INSERT INTO doctors (name, specialization, experience, hospital, phone, email, photo, certificate, license_no)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    prof["name"],
                    prof["specialization"],
                    prof["experience"],
                    prof["hospital"],
                    prof["phone"],
                    em,
                    prof["photo"],
                    prof["certificate"],
                    prof["license_no"],
                ),
            )

    # Ensure every Doctor user has a doctors row
    c.execute("SELECT email, name FROM users WHERE role = 'Doctor'")
    for demail, dname in c.fetchall():
        demail = (demail or "").lower().strip()
        if not demail:
            continue
        c.execute("SELECT 1 FROM doctors WHERE LOWER(email) = ?", (demail,))
        if c.fetchone() is None:
            c.execute(
                """INSERT INTO doctors (name, specialization, experience, hospital, phone, email, photo, certificate, license_no)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    dname or "Doctor",
                    "General Medicine",
                    "—",
                    "—",
                    "—",
                    demail,
                    "",
                    "",
                    "Pending",
                ),
            )

    # Default admin account (created once if missing)
    admin_email = "admin@gmail.com"
    c.execute("SELECT 1 FROM users WHERE LOWER(email) = ?", (admin_email,))
    if c.fetchone() is None:
        admin_password = bcrypt.hashpw("admin123".encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
        c.execute(
            """INSERT INTO users (name, email, password, role, last_login)
               VALUES (?, ?, ?, 'Admin', ?)""",
            ("Administrator", admin_email, admin_password, None),
        )

    conn.commit()
    conn.close()

def ensure_doctor_placeholder_images():
    """Create simple placeholder JPEGs when configured paths are missing."""
    for prof in DEFAULT_DOCTOR_PROFILES:
        for key in ("photo", "certificate"):
            path = (prof.get(key) or "").strip()
            if not path or os.path.isfile(path):
                continue
            folder = os.path.dirname(path)
            if folder:
                os.makedirs(folder, exist_ok=True)
            try:
                img = Image.new("RGB", (520, 400), (226, 232, 240))
                img.save(path, format="JPEG", quality=85)
            except OSError:
                pass


init_db()
ensure_doctor_placeholder_images()

# ═══════════════════════════════════════════════════════════════════
# AUTHENTICATION FUNCTIONS
# ═══════════════════════════════════════════════════════════════════

def register_user(name, email, password):
    """
    Register new user with automatic role assignment
    admin@gmail.com → Admin
    doctor@gmail.com → Doctor
    others → Patient
    """
    conn = sqlite3.connect('app.db')
    c = conn.cursor()
    try:
        email_lower = email.lower().strip()  # Normalize email
        
        # Assign role based on email
        if email_lower == "admin@gmail.com":
            role = "Admin"
        elif email_lower == "doctor@gmail.com":
            role = "Doctor"
        else:
            role = "Patient"
        
        # Hash password
        hashed_pw = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        
        # Insert user (store email in lowercase)
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        c.execute('''INSERT INTO users (name, email, password, role, last_login) 
                     VALUES (?, ?, ?, ?, ?)''', 
                  (name, email_lower, hashed_pw, role, timestamp))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def authenticate_user(email, password):
    """
    Authenticate user and return (name, role) tuple.
    Updates last_login on successful authentication.
    """
    conn = sqlite3.connect('app.db')
    c = conn.cursor()
    try:
        email_lower = email.lower().strip()  # Normalize email for comparison
        c.execute('SELECT name, password, role FROM users WHERE LOWER(email) = ?', (email_lower,))
        record = c.fetchone()
        
        if not record:
            return None
        
        user_name, hashed_pw, role = record
        
        # Verify password
        if bcrypt.checkpw(password.encode('utf-8'), hashed_pw.encode('utf-8')):
            # Update last_login
            timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            c.execute('UPDATE users SET last_login = ? WHERE LOWER(email) = ?', (timestamp, email_lower))
            conn.commit()
            return (user_name, role)
        else:
            return None
    finally:
        conn.close()

def create_doctor_account(name, email, password):
    """Create a doctor account (admin action). Returns (success, message)."""
    conn = sqlite3.connect('app.db')
    c = conn.cursor()
    try:
        email_lower = email.lower().strip()
        if not name.strip() or not email_lower or not password:
            return (False, "All fields are required.")

        c.execute("SELECT 1 FROM users WHERE LOWER(email) = ?", (email_lower,))
        if c.fetchone():
            return (False, "Email already registered.")

        hashed_pw = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        c.execute(
            '''INSERT INTO users (name, email, password, role, last_login)
               VALUES (?, ?, ?, 'Doctor', ?)''',
            (name.strip(), email_lower, hashed_pw, timestamp)
        )
        c.execute("SELECT 1 FROM doctors WHERE LOWER(email) = ?", (email_lower,))
        if c.fetchone() is None:
            c.execute(
                """INSERT INTO doctors (name, specialization, experience, hospital, phone, email, photo, certificate, license_no)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    name.strip(),
                    "General Medicine",
                    "Not specified",
                    "Not specified",
                    "Not specified",
                    email_lower,
                    "",
                    "",
                    "Pending",
                ),
            )
        conn.commit()
        return (True, "Doctor account created successfully.")
    except Exception as e:
        return (False, f"Failed to create doctor account: {e}")
    finally:
        conn.close()

# ═══════════════════════════════════════════════════════════════════
# PREDICTION STORAGE
# ═══════════════════════════════════════════════════════════════════

def save_prediction(user_email, result, probability, model_used):
    """Save prediction to database"""
    conn = sqlite3.connect('app.db')
    c = conn.cursor()
    try:
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        c.execute('''INSERT INTO predictions (user_email, result, probability, model_used, created_at)
                     VALUES (?, ?, ?, ?, ?)''',
                  (user_email, result, probability, model_used, timestamp))
        conn.commit()
    except Exception as e:
        st.error(f"Error saving prediction: {e}")
    finally:
        conn.close()

# ═══════════════════════════════════════════════════════════════════
# ADMIN DASHBOARD
# ═══════════════════════════════════════════════════════════════════

def admin_dashboard():
    """Admin dashboard with statistics and analytics"""
    st.markdown("# 👑 Admin Dashboard")
    
    conn = sqlite3.connect('app.db')
    c = conn.cursor()
    
    try:
        # Query statistics
        c.execute("SELECT COUNT(*) FROM users WHERE role = 'Patient'")
        total_patients = c.fetchone()[0]
        
        c.execute("SELECT COUNT(*) FROM users WHERE role = 'Doctor'")
        total_doctors = c.fetchone()[0]
        
        c.execute("SELECT COUNT(*) FROM users")
        total_users = c.fetchone()[0]
        
        c.execute("SELECT COUNT(*) FROM predictions")
        total_predictions = c.fetchone()[0]
        
        # Display metrics
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("👤 Total Patients", total_patients)
        with col2:
            st.metric("🩺 Total Doctors", total_doctors)
        with col3:
            st.metric("👥 Total Users", total_users)
        with col4:
            st.metric("📊 Total Predictions", total_predictions)
        
        st.divider()

        # Create doctor account (admin-only)
        st.subheader("🩺 Create Doctor Account")
        with st.form("create_doctor_form", clear_on_submit=True):
            doc_name = st.text_input("Doctor Name", placeholder="Enter full name")
            doc_email = st.text_input("Doctor Email", placeholder="doctor@example.com")
            doc_password = st.text_input("Doctor Password", type="password", placeholder="Set a temporary password")
            submit_doctor = st.form_submit_button("Create Doctor Account")

            if submit_doctor:
                ok, msg = create_doctor_account(doc_name, doc_email, doc_password)
                if ok:
                    st.success(msg)
                    st.info(f"Share these credentials:\n- Email: {doc_email.strip().lower()}\n- Password: {doc_password}")
                else:
                    st.error(msg)

        st.divider()
        
        # Diagnosis distribution chart
        st.subheader("📈 Diagnosis Distribution")
        c.execute("""SELECT result, COUNT(*) as count FROM predictions 
                     GROUP BY result ORDER BY count DESC""")
        diagnosis_data = c.fetchall()
        
        if diagnosis_data:
            diagnosis_dict = {row[0]: row[1] for row in diagnosis_data}
            st.bar_chart(diagnosis_dict)
        else:
            st.info("No prediction data available yet.")
        
        st.divider()
        
        # Recent predictions table
        st.subheader("📋 Recent Predictions (Last 10)")
        c.execute("""SELECT user_email, result, probability, model_used, created_at 
                     FROM predictions 
                     ORDER BY created_at DESC LIMIT 10""")
        predictions = c.fetchall()
        
        if predictions:
            df = pd.DataFrame(predictions, 
                columns=['User Email', 'Result', 'Probability', 'Model Used', 'Timestamp'])
            df['Probability'] = df['Probability'].apply(lambda x: f"{x*100:.2f}%")
            st.dataframe(df, use_container_width=True)
        else:
            st.info("No predictions recorded yet.")
        
        st.divider()
        
        # Registered users
        st.subheader("👥 Registered Users")
        c.execute("SELECT id, name, email, role, last_login FROM users ORDER BY id DESC")
        users = c.fetchall()
        if users:
            df_users = pd.DataFrame(users, columns=['ID', 'Name', 'Email', 'Role', 'Last Login'])
            st.dataframe(df_users, use_container_width=True)
        else:
            st.info("No users found in the database.")

        st.divider()
        
        # Today's active users
        st.subheader("📱 Today's Active Users")
        today = datetime.date.today().strftime("%Y-%m-%d")
        c.execute("""SELECT COUNT(*) FROM users 
                     WHERE last_login LIKE ?""", (f"{today}%",))
        active_today = c.fetchone()[0]
        st.info(f"✅ **{active_today}** active users today")
        
    except Exception as e:
        st.error(f"Dashboard error: {e}")
    finally:
        conn.close()

# ═══════════════════════════════════════════════════════════════════
# PATIENT HISTORY
# ═══════════════════════════════════════════════════════════════════

def patient_history():
    """Display patient's prediction history"""
    st.subheader("📜 Your Prediction History")
    
    user_email = st.session_state.get("user_email", "")
    
    if not user_email:
        st.warning("User email not found. Please log in again.")
        return
    
    conn = sqlite3.connect('app.db')
    c = conn.cursor()
    
    try:
        c.execute("""SELECT result, probability, model_used, created_at 
                     FROM predictions 
                     WHERE user_email = ?
                     ORDER BY created_at DESC""", (user_email,))
        history = c.fetchall()
        
        if history:
            # Summary stats
            col1, col2, col3 = st.columns(3)
            normal_count = sum(1 for h in history if h[0] == "Normal")
            osteopenia_count = sum(1 for h in history if h[0] == "Osteopenia")
            osteoporosis_count = sum(1 for h in history if h[0] == "Osteoporosis")
            
            with col1:
                st.metric("🟢 Normal", normal_count)
            with col2:
                st.metric("🟡 Osteopenia", osteopenia_count)
            with col3:
                st.metric("🔴 Osteoporosis", osteoporosis_count)
            
            st.divider()
            
            # Display history
            df = pd.DataFrame(history, 
                columns=['Diagnosis', 'Confidence', 'Model', 'Date'])
            df['Confidence'] = df['Confidence'].apply(lambda x: f"{x*100:.2f}%")
            st.dataframe(df, use_container_width=True)
        else:
            st.info("No predictions recorded yet. Make your first prediction above.")
    
    except Exception as e:
        st.error(f"History error: {e}")
    finally:
        conn.close()

# ═══════════════════════════════════════════════════════════════════
# DOCTOR VIEW
# ═══════════════════════════════════════════════════════════════════

def doctor_view():
    """Doctor can view all patient predictions"""
    st.subheader("🩺 Patient Predictions Viewer")
    
    conn = sqlite3.connect('app.db')
    c = conn.cursor()
    
    try:
        # Get all patients with predictions
        c.execute("SELECT DISTINCT user_email FROM predictions ORDER BY user_email")
        patients = [row[0] for row in c.fetchall()]
        
        if not patients:
            st.info("No patient records available yet.")
            return
        
        # Filter by patient
        selected_patient = st.selectbox("Select Patient Email", patients)
        
        if selected_patient:
            c.execute("""SELECT result, probability, model_used, created_at 
                         FROM predictions 
                         WHERE user_email = ?
                         ORDER BY created_at DESC""", (selected_patient,))
            predictions = c.fetchall()
            
            if predictions:
                st.write(f"### Predictions for {selected_patient}")
                
                # Summary stats
                col1, col2, col3 = st.columns(3)
                total = len(predictions)
                normal = sum(1 for p in predictions if p[0] == "Normal")
                risk = sum(1 for p in predictions if p[0] in ["Osteopenia", "Osteoporosis"])
                
                with col1:
                    st.metric("Total Records", total)
                with col2:
                    st.metric("Normal", normal)
                with col3:
                    st.metric("At Risk", risk)
                
                st.divider()
                
                # Display predictions
                df = pd.DataFrame(predictions, columns=['Diagnosis', 'Confidence', 'Model', 'Date'])
                df['Confidence'] = df['Confidence'].apply(lambda x: f"{x*100:.2f}%")
                st.dataframe(df, use_container_width=True)
    
    except Exception as e:
        st.error(f"Doctor view error: {e}")
    finally:
        conn.close()

# ═══════════════════════════════════════════════════════════════════
# STREAMLIT CHAT FUNCTIONS
# ═══════════════════════════════════════════════════════════════════

def save_chat_message(sender_email, receiver_email, message, message_type="text"):
    """Save chat message to database"""
    conn = sqlite3.connect('app.db')
    c = conn.cursor()
    try:
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        c.execute('''INSERT INTO chat_messages (sender_email, receiver_email, message, message_type, created_at)
                     VALUES (?, ?, ?, ?, ?)''',
                  (sender_email.lower(), receiver_email.lower(), message, message_type, timestamp))
        conn.commit()
    except Exception as e:
        st.error(f"Error saving message: {e}")
    finally:
        conn.close()

def get_chat_messages(user1_email, user2_email):
    """Get all chat messages between two users"""
    conn = sqlite3.connect('app.db')
    c = conn.cursor()
    try:
        c.execute('''SELECT sender_email, message, created_at FROM chat_messages 
                     WHERE (sender_email = ? AND receiver_email = ?) 
                        OR (sender_email = ? AND receiver_email = ?)
                     ORDER BY created_at ASC''',
                  (user1_email.lower(), user2_email.lower(), user2_email.lower(), user1_email.lower()))
        return c.fetchall()
    finally:
        conn.close()

def get_all_doctors():
    """Get list of all doctors"""
    conn = sqlite3.connect('app.db')
    c = conn.cursor()
    try:
        c.execute("SELECT email, name FROM users WHERE role = 'Doctor' ORDER BY name")
        return c.fetchall()
    finally:
        conn.close()


def get_all_doctors_detailed():
    """Doctor profiles joined with active Doctor accounts."""
    conn = sqlite3.connect("app.db")
    c = conn.cursor()
    try:
        c.execute(
            """
            SELECT d.doctor_id, d.name, d.specialization, d.experience, d.hospital,
                   d.phone, d.email, d.photo, d.certificate, d.license_no
            FROM doctors d
            INNER JOIN users u ON LOWER(u.email) = LOWER(d.email)
            WHERE u.role = 'Doctor'
            ORDER BY d.name
            """
        )
        cols = [
            "doctor_id",
            "name",
            "specialization",
            "experience",
            "hospital",
            "phone",
            "email",
            "photo",
            "certificate",
            "license_no",
        ]
        return [dict(zip(cols, row)) for row in c.fetchall()]
    finally:
        conn.close()


def patient_doctor_directory_ui():
    """List doctors, show profile card, Start Chat → session + chat view."""
    st.markdown(
        """
        <style>
        .doc-profile-wrap {
            background: linear-gradient(145deg, #ffffff 0%, #f0f4ff 100%);
            border: 1px solid #e2e8f0;
            border-radius: 16px;
            padding: 1.5rem 1.75rem;
            margin: 1rem 0 1.5rem 0;
            box-shadow: 0 10px 40px rgba(15, 23, 42, 0.06);
        }
        .doc-profile-wrap h3 { margin-top: 0; color: #1e293b; }
        .doc-meta { color: #475569; font-size: 0.95rem; line-height: 1.6; }
        .doc-license {
            display: inline-block;
            margin-top: 0.75rem;
            padding: 0.35rem 0.75rem;
            background: #e0e7ff;
            color: #3730a3;
            border-radius: 8px;
            font-weight: 600;
            font-size: 0.9rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    st.subheader("🩺 Available doctors")
    st.caption("Select a doctor to view their profile, then start a secure chat.")

    doctors = get_all_doctors_detailed()
    if not doctors:
        st.info("No doctors are available yet. Please check back later.")
        return

    labels = [f"{d['name']} — {d['email']}" for d in doctors]
    pick = st.selectbox("Choose a doctor", labels, key="patient_doctor_pick")
    doc = doctors[labels.index(pick)]

    st.markdown('<div class="doc-profile-wrap">', unsafe_allow_html=True)
    st.markdown(f"### {doc['name']}")

    col_a, col_b = st.columns([1, 1.4])
    with col_a:
        st.markdown("**Profile photo**")
        ppath = (doc.get("photo") or "").strip()
        if ppath and os.path.isfile(ppath):
            st.image(ppath, width=180)
        else:
            st.markdown(
                '<div style="padding:2rem;text-align:center;background:#f1f5f9;border-radius:12px;color:#64748b;">No photo on file</div>',
                unsafe_allow_html=True,
            )
    with col_b:
        st.markdown(
            f"""
<div class="doc-meta">

**Specialization:** {doc.get('specialization') or '—'}  

**Experience:** {doc.get('experience') or '—'}  

**Hospital / Clinic:** {doc.get('hospital') or '—'}  

**Phone:** {doc.get('phone') or '—'}  

**Email:** {doc.get('email') or '—'}  

</div>
""",
            unsafe_allow_html=True,
        )
        lic = doc.get("license_no") or "—"
        st.markdown(f'<span class="doc-license">License: {lic}</span>', unsafe_allow_html=True)

    st.markdown("**Medical certificate**")
    cpath = (doc.get("certificate") or "").strip()
    if cpath and os.path.isfile(cpath):
        st.image(cpath, width=300)
    else:
        st.caption("Certificate image not on file (add file path in database under `assets/doctors/`).")

    c1, c2 = st.columns([1, 1])
    with c1:
        if st.button("💬 Start Chat", type="primary", use_container_width=True, key="btn_start_chat_doctor"):
            st.session_state["selected_doctor_email"] = (doc.get("email") or "").lower().strip()
            st.session_state["show_chat"] = True
            st.rerun()
    with c2:
        cur = st.session_state.get("selected_doctor_email")
        if cur and cur == (doc.get("email") or "").lower().strip():
            st.success("This doctor is your active chat contact.")

    st.markdown("</div>", unsafe_allow_html=True)

def get_all_patients_with_messages(doctor_email):
    """Get list of patients who have messaged the doctor"""
    conn = sqlite3.connect('app.db')
    c = conn.cursor()
    try:
        c.execute('''SELECT DISTINCT sender_email FROM chat_messages 
                     WHERE receiver_email = ? ORDER BY created_at DESC''', (doctor_email.lower(),))
        patient_emails = c.fetchall()
        patients = []
        for (email,) in patient_emails:
            c.execute("SELECT name FROM users WHERE email = ?", (email,))
            result = c.fetchone()
            if result:
                patients.append((email, result[0]))
        return patients
    finally:
        conn.close()

def patient_chat_ui():
    """Chat interface for patients"""
    st.subheader("💬 Chat with Doctor")
    
    user_email = st.session_state.get("user_email", "")
    doctors = get_all_doctors()
    
    if not doctors:
        st.info("No doctors available at the moment.")
        return

    doctor_email = None
    preset = (st.session_state.get("selected_doctor_email") or "").lower().strip()
    if preset:
        for em, nm in doctors:
            if em.lower() == preset:
                doctor_email = em.lower()
                st.markdown(f"**Active doctor:** {nm}  \n`{doctor_email}`")
                if st.button("← Pick a different doctor", key="patient_chat_change_doctor"):
                    st.session_state["selected_doctor_email"] = None
                    st.session_state["show_chat"] = False
                    st.rerun()
                break
    if doctor_email is None:
        doctor_options = {f"{name} ({email})": email for email, name in doctors}
        selected_doctor_name = st.selectbox("Select Doctor", sorted(doctor_options.keys()))
        doctor_email = doctor_options[selected_doctor_name].lower().strip()
        st.session_state["selected_doctor_email"] = doctor_email

    section_type = st.radio("Message Section", ["Normal", "Emergency"], horizontal=True)
    if section_type == "Emergency":
        st.warning("Emergency section selected — doctor will see this as urgent.")
    else:
        st.info("Normal section selected.")
    
    st.divider()
    
    # Display chat history grouped by section
    messages = get_chat_messages(user_email, doctor_email)
    normal_msgs = [(s, m, t) for s, m, t in messages if s != "" and (True)]
    emergency_msgs = []
    # Fetch raw message types
    conn = sqlite3.connect('app.db')
    c = conn.cursor()
    try:
        c.execute('''SELECT sender_email, message, message_type, created_at FROM chat_messages
                     WHERE (sender_email = ? AND receiver_email = ?) OR (sender_email = ? AND receiver_email = ?)
                     ORDER BY created_at ASC''',
                  (user_email.lower(), doctor_email.lower(), doctor_email.lower(), user_email.lower()))
        raw_messages = c.fetchall()
    finally:
        conn.close()

    normal_msgs = [(s, m, t) for s, m, tp, t in raw_messages if tp != "emergency"]
    emergency_msgs = [(s, m, t) for s, m, tp, t in raw_messages if tp == "emergency"]

    if emergency_msgs:
        st.markdown("### 🚨 Emergency Section")
        for sender, msg, timestamp in emergency_msgs:
            prefix = "You" if sender == user_email else "Doctor"
            st.error(f"**{prefix}** ({timestamp}): {msg}")
    if normal_msgs:
        st.markdown("### ✅ Normal Section")
        for sender, msg, timestamp in normal_msgs:
            prefix = "You" if sender == user_email else "Doctor"
            st.write(f"**{prefix}** ({timestamp}): {msg}")
    if not messages:
        st.info("No messages yet. Start the conversation!")
    
    st.divider()
    
    # Send message
    col1, col2 = st.columns([4, 1])
    with col1:
        new_message = st.text_input("Type your message:", key="patient_msg")
    with col2:
        if st.button("Send", key="send_patient_msg"):
            if new_message.strip():
                save_chat_message(user_email, doctor_email, new_message, message_type=section_type.lower())
                st.success("Message sent!")
                st.rerun()
            else:
                st.warning("Please type a message.")

def doctor_chat_ui():
    """Chat interface for doctors"""
    st.subheader("🩺 Patient Messages")
    
    user_email = st.session_state.get("user_email", "")
    patients = get_all_patients_with_messages(user_email)
    
    if not patients:
        st.info("No patient messages yet.")
        return
    
    # Select patient
    patient_options = {f"{name} ({email})": email for email, name in patients}
    selected_patient_name = st.selectbox("Select Patient", list(patient_options.keys()))
    patient_email = patient_options[selected_patient_name]
    
    view_section = st.radio("View Section", ["All", "Normal", "Emergency"], horizontal=True)
    if view_section == "Emergency":
        st.warning("Showing only emergency messages.")
    elif view_section == "Normal":
        st.info("Showing only normal messages.")
    
    st.divider()
    
    conn = sqlite3.connect('app.db')
    c = conn.cursor()
    try:
        c.execute('''SELECT sender_email, message, message_type, created_at FROM chat_messages
                     WHERE (sender_email = ? AND receiver_email = ?) OR (sender_email = ? AND receiver_email = ?)
                     ORDER BY created_at ASC''',
                  (user_email.lower(), patient_email.lower(), patient_email.lower(), user_email.lower()))
        raw_messages = c.fetchall()
    finally:
        conn.close()

    if view_section == "Emergency":
        filtered = [(s, m, t) for s, m, tp, t in raw_messages if tp == "emergency"]
    elif view_section == "Normal":
        filtered = [(s, m, t) for s, m, tp, t in raw_messages if tp != "emergency"]
    else:
        filtered = [(s, m, t) for s, m, tp, t in raw_messages]

    if filtered:
        for sender, msg, timestamp in filtered:
            if sender == user_email:
                st.write(f"🟩 **You** ({timestamp}): {msg}")
            else:
                st.write(f"🟦 **Patient** ({timestamp}): {msg}")
    else:
        st.info("No messages in this section yet.")
    
    st.divider()
    
    col1, col2 = st.columns([4, 1])
    with col1:
        new_message = st.text_input("Type your message:", key="doctor_msg")
    with col2:
        if st.button("Send", key="send_doctor_msg"):
            if new_message.strip():
                save_chat_message(user_email, patient_email, new_message, message_type=view_section.lower() if view_section != "All" else "normal")
                st.success("Message sent!")
                st.rerun()
            else:
                st.warning("Please type a message.")

# ═══════════════════════════════════════════════════════════════════
# PAGE SETUP
# ═══════════════════════════════════════════════════════════════════

st.set_page_config(
    page_title="Osteoporosis Detection System",
    page_icon="🦴",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Load ML models
CLINICAL_FEATURES = [
    "SPINE_BMD", "SPINE_TSCORE", "HIP_BMD", "HIP_TSCORE",
    "HIPNECK_BMD", "HIPNECK_TSCORE", "HEIGHT", "AGE_GROUP",
    "BIRTHDATE_GROUP", "MENOPAUSE_YEAR_GROUP"
]

@st.cache_resource
def load_models():
    models = {}
    try:
        if os.path.exists("osteoporosis_rf_model.pkl"):
            models["Random Forest"] = joblib.load("osteoporosis_rf_model.pkl")
    except Exception as e:
        st.warning(f"Could not load Random Forest model: {e}")
    try:
        if os.path.exists("svm_model.pkl"):
            models["SVM"] = joblib.load("svm_model.pkl")
    except Exception as e:
        st.warning(f"Could not load SVM model: {e}")
    try:
        if os.path.exists("GB_osteoporosis_model.pkl"):
            models["Gradient Boosting"] = joblib.load("GB_osteoporosis_model.pkl")
    except Exception as e:
        st.warning(f"Could not load Gradient Boosting model: {e}")
    try:
        if os.path.exists("XGBoost_osteoporosis_model.json"):
            import xgboost as xgb
            xgb_clf = xgb.XGBClassifier()
            xgb_clf.load_model("XGBoost_osteoporosis_model.json")
            models["XGBoost"] = xgb_clf
    except Exception as e:
        st.warning(f"Could not load XGBoost model: {e}")
    try:
        if os.path.exists("LightGBM_osteoporosis_model.txt"):
            import lightgbm as lgb
            models["LightGBM"] = lgb.Booster(model_file="LightGBM_osteoporosis_model.txt")
    except Exception as e:
        st.warning(f"Could not load LightGBM model: {e}")
    try:
        if os.path.exists("MLP_osteoporosis_clinical.h5"):
            models["MLP"] = load_model("MLP_osteoporosis_clinical.h5")
    except Exception as e:
        st.warning(f"Could not load MLP model: {e}")
    
    try:
        scaler = joblib.load("clinical_scaler.pkl") if os.path.exists("clinical_scaler.pkl") else None
    except Exception as e:
        st.warning(f"Could not load scaler: {e}")
        scaler = None
    try:
        encoder = joblib.load("label_encoder.pkl") if os.path.exists("label_encoder.pkl") else None
    except Exception as e:
        st.warning(f"Could not load encoder: {e}")
        encoder = None
    try:
        cnn_model = load_model("osteoporosis_cnn_dxa.h5") if os.path.exists("osteoporosis_cnn_dxa.h5") else None
    except Exception as e:
        st.warning(f"Could not load CNN model: {e}")
        cnn_model = None
    
    return models, scaler, encoder, cnn_model

models_dict, scaler, label_encoder, cnn_model = load_models()
CLASS_NAMES = list(label_encoder.classes_) if label_encoder is not None else ["Normal", "Osteopenia", "Osteoporosis"]

# Session state initialization
if "logged_in" not in st.session_state:
    st.session_state["logged_in"] = False
if "user_name" not in st.session_state:
    st.session_state["user_name"] = ""
if "user_email" not in st.session_state:
    st.session_state["user_email"] = ""
if "role" not in st.session_state:
    st.session_state["role"] = ""
if "show_register" not in st.session_state:
    st.session_state["show_register"] = False
if "selected_doctor_email" not in st.session_state:
    st.session_state["selected_doctor_email"] = None

# ─────────────────────────────────────────────────
# PREMIUM UI - CSS STYLING
# ─────────────────────────────────────────────────

PREMIUM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

/* ═══ GLOBAL ═══ */
.stApp {
    background: linear-gradient(135deg, #0a0e27 0%, #1a1040 50%, #0d1530 100%) !important;
    font-family: 'Inter', -apple-system, sans-serif !important;
    color: #e2e8f0 !important;
}
html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, sans-serif !important;
}
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
header[data-testid="stHeader"] {
    background: rgba(10, 14, 39, 0.8) !important;
    backdrop-filter: blur(20px);
}

/* ═══ SCROLLBAR ═══ */
::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: rgba(124,58,237,0.4); border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: #7c3aed; }

/* ═══ SIDEBAR ═══ */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #12153a 0%, #1a1040 100%) !important;
    border-right: 1px solid rgba(124,58,237,0.15) !important;
}
[data-testid="stSidebar"] [data-testid="stMarkdown"] {
    color: #e2e8f0;
}

/* ═══ INPUTS ═══ */
.stTextInput > div > div > input,
.stNumberInput > div > div > input {
    background: rgba(255,255,255,0.05) !important;
    border: 1px solid rgba(124,58,237,0.25) !important;
    border-radius: 12px !important;
    color: #e2e8f0 !important;
    padding: 12px 16px !important;
    font-family: 'Inter', sans-serif !important;
    transition: all 0.3s ease !important;
}
.stTextInput > div > div > input:focus,
.stNumberInput > div > div > input:focus {
    border-color: #7c3aed !important;
    box-shadow: 0 0 20px rgba(124,58,237,0.15) !important;
}
.stTextInput label, .stNumberInput label, .stSelectbox label, .stFileUploader label {
    color: #94a3b8 !important;
    font-weight: 500 !important;
    font-size: 0.9rem !important;
}
.stSelectbox > div > div {
    background: rgba(255,255,255,0.05) !important;
    border: 1px solid rgba(124,58,237,0.25) !important;
    border-radius: 12px !important;
    color: #e2e8f0 !important;
}

/* ═══ BUTTONS ═══ */
.stButton > button {
    background: linear-gradient(135deg, #7c3aed 0%, #06b6d4 100%) !important;
    color: white !important;
    border: none !important;
    border-radius: 12px !important;
    padding: 10px 28px !important;
    font-weight: 600 !important;
    font-family: 'Inter', sans-serif !important;
    font-size: 0.95rem !important;
    letter-spacing: 0.3px;
    transition: all 0.3s ease !important;
    box-shadow: 0 4px 15px rgba(124,58,237,0.25);
}
.stButton > button:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 8px 30px rgba(124,58,237,0.4) !important;
}
.stButton > button:active {
    transform: translateY(0) !important;
}

/* ═══ TABS ═══ */
.stTabs [data-baseweb="tab-list"] {
    background: rgba(255,255,255,0.03) !important;
    border-radius: 16px !important;
    padding: 6px !important;
    gap: 6px !important;
    border: 1px solid rgba(124,58,237,0.12);
}
.stTabs [data-baseweb="tab"] {
    border-radius: 12px !important;
    color: #64748b !important;
    font-weight: 500 !important;
    padding: 12px 20px !important;
    transition: all 0.3s ease !important;
    background: transparent !important;
}
.stTabs [aria-selected="true"] {
    background: linear-gradient(135deg, #7c3aed, #06b6d4) !important;
    color: white !important;
    font-weight: 600 !important;
    box-shadow: 0 4px 15px rgba(124,58,237,0.3);
}

/* ═══ METRICS ═══ */
[data-testid="stMetric"] {
    background: rgba(255,255,255,0.04) !important;
    backdrop-filter: blur(20px);
    border: 1px solid rgba(124,58,237,0.15) !important;
    border-radius: 16px !important;
    padding: 20px 24px !important;
    transition: all 0.3s ease !important;
}
[data-testid="stMetric"]:hover {
    border-color: rgba(124,58,237,0.4) !important;
    transform: translateY(-4px);
    box-shadow: 0 12px 30px rgba(124,58,237,0.12);
}
[data-testid="stMetric"] label {
    color: #94a3b8 !important;
    font-weight: 500 !important;
    font-size: 0.85rem !important;
}
[data-testid="stMetric"] [data-testid="stMetricValue"] {
    color: #f1f5f9 !important;
    font-weight: 700 !important;
    font-size: 1.8rem !important;
}

/* ═══ DATAFRAME ═══ */
.stDataFrame {
    border-radius: 16px !important;
    overflow: hidden !important;
    border: 1px solid rgba(124,58,237,0.15) !important;
}

/* ═══ DIVIDER ═══ */
hr {
    border-color: rgba(124,58,237,0.12) !important;
    margin: 1.5rem 0 !important;
}

/* ═══ FILE UPLOADER ═══ */
[data-testid="stFileUploader"] {
    background: rgba(255,255,255,0.03);
    border: 2px dashed rgba(124,58,237,0.25);
    border-radius: 16px;
    padding: 20px;
    transition: all 0.3s ease;
}
[data-testid="stFileUploader"]:hover {
    border-color: rgba(124,58,237,0.5);
}

/* ═══ ALERTS ═══ */
[data-testid="stAlert"] {
    border-radius: 12px !important;
    backdrop-filter: blur(10px);
}

/* ═══ EXPANDER ═══ */
.streamlit-expanderHeader {
    background: rgba(255,255,255,0.03) !important;
    border-radius: 12px !important;
    color: #e2e8f0 !important;
}

/* ═══ RADIO ═══ */
.stRadio label {
    color: #94a3b8 !important;
}
.stRadio [role="radiogroup"] label {
    color: #e2e8f0 !important;
}

/* ═══ CHECKBOX ═══ */
.stCheckbox label span {
    color: #94a3b8 !important;
}

/* ═══ CUSTOM CLASSES ═══ */
.glass-card {
    background: rgba(255,255,255,0.04);
    backdrop-filter: blur(24px);
    border: 1px solid rgba(124,58,237,0.18);
    border-radius: 20px;
    padding: 2rem 2.5rem;
    box-shadow: 0 8px 32px rgba(0,0,0,0.3);
    transition: all 0.4s ease;
}
.glass-card:hover {
    border-color: rgba(124,58,237,0.35);
    box-shadow: 0 16px 48px rgba(124,58,237,0.1);
}

.hero-title {
    font-size: 2.8rem;
    font-weight: 800;
    background: linear-gradient(135deg, #c084fc 0%, #7c3aed 30%, #06b6d4 70%, #22d3ee 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    text-align: center;
    margin-bottom: 0.3rem;
    line-height: 1.2;
    letter-spacing: -0.5px;
}

.hero-subtitle {
    text-align: center;
    color: #64748b;
    font-size: 1.1rem;
    font-weight: 400;
    margin-bottom: 2rem;
}

.login-header {
    text-align: center;
    padding: 2rem 0 1.5rem 0;
}
.login-header h1 {
    font-size: 2.2rem;
    font-weight: 800;
    background: linear-gradient(135deg, #c084fc, #06b6d4);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    margin-bottom: 0.5rem;
}
.login-header p {
    color: #64748b;
    font-size: 1rem;
}

.login-card-title {
    font-size: 1.2rem;
    font-weight: 700;
    color: #e2e8f0;
    margin-bottom: 0.3rem;
    display: flex;
    align-items: center;
    gap: 8px;
}
.login-card-subtitle {
    font-size: 0.85rem;
    color: #64748b;
    margin-bottom: 1rem;
}

.result-card {
    border-radius: 20px;
    padding: 2rem;
    margin: 1rem 0;
    backdrop-filter: blur(20px);
    animation: fadeInUp 0.5s ease;
}
.result-normal {
    background: linear-gradient(135deg, rgba(34,197,94,0.12), rgba(16,185,129,0.08));
    border: 1px solid rgba(34,197,94,0.25);
}
.result-osteopenia {
    background: linear-gradient(135deg, rgba(245,158,11,0.12), rgba(251,191,36,0.08));
    border: 1px solid rgba(245,158,11,0.25);
}
.result-osteoporosis {
    background: linear-gradient(135deg, rgba(239,68,68,0.12), rgba(248,113,113,0.08));
    border: 1px solid rgba(239,68,68,0.25);
}
.result-label {
    font-size: 1.5rem;
    font-weight: 700;
    margin-bottom: 0.5rem;
}
.result-confidence {
    font-size: 1rem;
    color: #94a3b8;
    margin-bottom: 1rem;
}

.prob-bar-container {
    background: rgba(255,255,255,0.06);
    border-radius: 10px;
    height: 28px;
    margin: 8px 0;
    overflow: hidden;
    position: relative;
}
.prob-bar {
    height: 100%;
    border-radius: 10px;
    display: flex;
    align-items: center;
    padding-left: 12px;
    font-size: 0.8rem;
    font-weight: 600;
    color: white;
    transition: width 1s ease;
}
.prob-bar-normal { background: linear-gradient(90deg, #22c55e, #16a34a); }
.prob-bar-osteopenia { background: linear-gradient(90deg, #f59e0b, #d97706); }
.prob-bar-osteoporosis { background: linear-gradient(90deg, #ef4444, #dc2626); }

.sidebar-profile {
    background: rgba(255,255,255,0.04);
    border: 1px solid rgba(124,58,237,0.15);
    border-radius: 16px;
    padding: 1.2rem;
    margin-bottom: 1rem;
    text-align: center;
}
.sidebar-profile h4 {
    color: #e2e8f0;
    margin: 0.5rem 0 0.2rem;
    font-size: 1rem;
}
.sidebar-profile .role-badge {
    display: inline-block;
    padding: 4px 12px;
    border-radius: 20px;
    font-size: 0.75rem;
    font-weight: 600;
    letter-spacing: 0.5px;
}
.badge-admin { background: linear-gradient(135deg, #f59e0b, #d97706); color: #1a1040; }
.badge-doctor { background: linear-gradient(135deg, #06b6d4, #0891b2); color: white; }
.badge-patient { background: linear-gradient(135deg, #7c3aed, #6d28d9); color: white; }

.feature-card {
    background: rgba(255,255,255,0.04);
    backdrop-filter: blur(16px);
    border: 1px solid rgba(124,58,237,0.12);
    border-radius: 16px;
    padding: 1.5rem;
    text-align: center;
    transition: all 0.3s ease;
}
.feature-card:hover {
    border-color: rgba(124,58,237,0.3);
    transform: translateY(-4px);
    box-shadow: 0 12px 30px rgba(124,58,237,0.1);
}
.feature-card .icon { font-size: 2.5rem; margin-bottom: 0.8rem; }
.feature-card h4 { color: #e2e8f0; margin: 0; font-weight: 600; }
.feature-card p { color: #64748b; font-size: 0.85rem; margin: 0.5rem 0 0; }

@keyframes fadeInUp {
    from { opacity: 0; transform: translateY(20px); }
    to { opacity: 1; transform: translateY(0); }
}
@keyframes pulse-glow {
    0%, 100% { box-shadow: 0 0 20px rgba(124,58,237,0.1); }
    50% { box-shadow: 0 0 40px rgba(124,58,237,0.2); }
}
.animate-in {
    animation: fadeInUp 0.6s ease forwards;
}
</style>
"""

def apply_custom_css():
    st.markdown(PREMIUM_CSS, unsafe_allow_html=True)

# ─────────────────────────────────────────────────
# AUTH FORMS
# ─────────────────────────────────────────────────

# ─────────────────────────────────────────────────
# AUTH FORMS (Simplified)
# ─────────────────────────────────────────────────

def admin_doctor_login():
    st.write("Use admin/doctor credentials")
    admin_email = st.text_input("Email", placeholder="Enter your email", key="admin_email")
    admin_pass = st.text_input("Password", type="password", placeholder="Enter your password", key="admin_pass")
    admin_rem = st.checkbox("Remember me", key="admin_rem")
    
    if st.button("Login as Admin/Doctor"):
        if admin_email and admin_pass:
            result = authenticate_user(admin_email, admin_pass)
            if result:
                user_name, role = result
                if role in ("Admin", "Doctor"):
                    st.session_state["logged_in"] = True
                    st.session_state["user_name"] = user_name
                    st.session_state["user_email"] = admin_email
                    st.session_state["role"] = role
                    st.rerun()
                else:
                    st.error("This login is for Admin/Doctor accounts only.")
            else:
                st.error("Invalid email or password.")
        else:
            st.warning("Enter credentials")


def patient_login():
    st.write("Use user credentials")
    patient_email = st.text_input("Email", placeholder="Enter your email", key="user_email")
    patient_pass = st.text_input("Password", type="password", placeholder="Enter your password", key="user_pass")
    patient_rem = st.checkbox("Remember me", key="user_rem")
    
    if st.button("Login as User"):
        if patient_email and patient_pass:
            result = authenticate_user(patient_email, patient_pass)
            if result:
                user_name, role = result
                if role == "Patient":
                    st.session_state["logged_in"] = True
                    st.session_state["user_name"] = user_name
                    st.session_state["user_email"] = patient_email
                    st.session_state["role"] = role
                    st.rerun()
                else:
                    st.error("This login is for user accounts only.")
            else:
                st.error("Invalid email or password.")
        else:
            st.warning("Enter credentials")





def register_patient():
    st.markdown("### Create User Account", unsafe_allow_html=True)
    st.write("Register a new User account to use the system.")
    reg_name = st.text_input("Full Name", placeholder="Enter your full name", key="reg_name", label_visibility="collapsed")
    reg_email = st.text_input("Email", placeholder="Enter your email", key="reg_email", label_visibility="collapsed")
    reg_password = st.text_input("Password", type="password", placeholder="Enter your password", key="reg_password", label_visibility="collapsed")
    reg_confirm = st.text_input("Confirm Password", type="password", placeholder="Confirm your password", key="reg_confirm", label_visibility="collapsed")

    if st.button("Create User Account", key="create_patient_account"):
        if not reg_name or not reg_email or not reg_password or not reg_confirm:
            st.warning("Please complete all fields.")
        elif reg_password != reg_confirm:
            st.error("Passwords do not match.")
        elif reg_email.lower().strip() in ["admin@gmail.com", "doctor@gmail.com"]:
            st.error("Admin/Doctor accounts cannot be created here.")
        else:
            if register_user(reg_name, reg_email, reg_password):
                st.success("Account created successfully. You can now log in.")
                st.session_state["show_register"] = False
            else:
                st.error("Email already registered.")


# ─────────────────────────────────────────────────
# AUTH PAGE RENDERER
# ─────────────────────────────────────────────────

if not st.session_state["logged_in"]:
    apply_custom_css()

    # ─── HERO HEADER ───
    st.markdown("""
    <div class="login-header animate-in">
        <h1>🦴 OsteoAI</h1>
        <p>AI-Powered Osteoporosis Detection & Bone Health Platform</p>
    </div>
    """, unsafe_allow_html=True)

    # ─── FEATURE CARDS ───
    fc1, fc2, fc3 = st.columns(3)
    with fc1:
        st.markdown('<div class="feature-card animate-in"><div class="icon">🧪</div><h4>Clinical Analysis</h4><p>10+ bone density parameters</p></div>', unsafe_allow_html=True)
    with fc2:
        st.markdown('<div class="feature-card animate-in"><div class="icon">🖼️</div><h4>DXA Scan AI</h4><p>CNN-powered image analysis</p></div>', unsafe_allow_html=True)
    with fc3:
        st.markdown('<div class="feature-card animate-in"><div class="icon">💬</div><h4>Doctor Chat</h4><p>Connect with specialists</p></div>', unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    col1, col2 = st.columns(2)

    # ─── LEFT → ADMIN / DOCTOR ───
    with col1:
        st.markdown('<div class="glass-card animate-in">', unsafe_allow_html=True)
        st.markdown('<div class="login-card-title">🛡️ Admin / Doctor Portal</div>', unsafe_allow_html=True)
        st.markdown('<div class="login-card-subtitle">Access administrative and clinical tools</div>', unsafe_allow_html=True)

        admin_email = st.text_input("Email", placeholder="Enter your email", key="admin_email")
        admin_pass = st.text_input("Password", type="password", placeholder="Enter your password", key="admin_pass")

        if st.button("Sign In as Admin / Doctor", key="admin_login", use_container_width=True):
            if admin_email and admin_pass:
                result = authenticate_user(admin_email, admin_pass)
                if result:
                    user_name, role = result
                    if role in ("Admin", "Doctor"):
                        st.session_state["logged_in"] = True
                        st.session_state["user_name"] = user_name
                        st.session_state["user_email"] = admin_email
                        st.session_state["role"] = role
                        st.rerun()
                    else:
                        st.error("This login is for Admin/Doctor accounts only.")
                else:
                    st.error("Invalid email or password.")
            else:
                st.warning("Please enter your credentials.")
        st.markdown('</div>', unsafe_allow_html=True)

    # ─── RIGHT → PATIENT ───
    with col2:
        st.markdown('<div class="glass-card animate-in">', unsafe_allow_html=True)
        st.markdown('<div class="login-card-title">👤 Patient Portal</div>', unsafe_allow_html=True)
        st.markdown('<div class="login-card-subtitle">Check your bone health & connect with doctors</div>', unsafe_allow_html=True)

        patient_email = st.text_input("Email", placeholder="Enter your email", key="patient_email")
        patient_pass = st.text_input("Password", type="password", placeholder="Enter your password", key="patient_pass")

        if st.button("Sign In as Patient", key="patient_login", use_container_width=True):
            if patient_email and patient_pass:
                result = authenticate_user(patient_email, patient_pass)
                if result:
                    user_name, role = result
                    if role == "Patient":
                        st.session_state["logged_in"] = True
                        st.session_state["user_name"] = user_name
                        st.session_state["user_email"] = patient_email
                        st.session_state["role"] = role
                        st.rerun()
                    else:
                        st.error("This login is for patient accounts only.")
                else:
                    st.error("Invalid email or password.")
            else:
                st.warning("Please enter your credentials.")

        st.markdown('<hr style="border-color: rgba(124,58,237,0.15); margin: 1.5rem 0;">', unsafe_allow_html=True)

        if st.button("✨ Create New Account", key="toggle_register", use_container_width=True):
            st.session_state["show_register"] = not st.session_state["show_register"]

        if st.session_state["show_register"]:
            register_patient()
        st.markdown('</div>', unsafe_allow_html=True)

    # ─── FOOTER ───
    st.markdown("""
    <div style="text-align:center; margin-top:3rem; color:#475569; font-size:0.8rem;">
        <p>Powered by Deep Learning & Clinical Bone Densitometry Data</p>
        <p style="color:#64748b;">🔒 Your data is encrypted and secure</p>
    </div>
    """, unsafe_allow_html=True)

    st.stop()

# ═══════════════════════════════════════════════════════════════════
# MAIN APP - AUTHENTICATED USER
# ═══════════════════════════════════════════════════════════════════

apply_custom_css()

# ─── Gradient header ───
st.markdown("""
<div class="animate-in">
    <div class="hero-title">🦴 Osteoporosis Detection System</div>
    <div class="hero-subtitle">AI-powered prediction using Clinical Data & DXA Imaging</div>
</div>
""", unsafe_allow_html=True)

# ─── Sidebar profile ───
role = st.session_state.get("role", "Patient")
role_icon = "👑" if role == "Admin" else "🩺" if role == "Doctor" else "👤"
badge_class = "badge-admin" if role == "Admin" else "badge-doctor" if role == "Doctor" else "badge-patient"

st.sidebar.markdown(f"""
<div class="sidebar-profile">
    <div style="font-size:2.5rem;">{role_icon}</div>
    <h4>{st.session_state['user_name']}</h4>
    <span class="role-badge {badge_class}">{role.upper()}</span>
</div>
""", unsafe_allow_html=True)

if st.sidebar.button("🚪 Log Out", use_container_width=True):
    st.session_state["logged_in"] = False
    st.session_state["user_name"] = ""
    st.session_state["user_email"] = ""
    st.session_state["role"] = ""
    st.session_state["show_chat"] = False
    st.session_state["selected_doctor_email"] = None
    st.rerun()

st.sidebar.divider()

# ═══════════════════════════════════════════════════════════════════
# CHAT INTEGRATION - SIDEBAR BUTTONS
# ═══════════════════════════════════════════════════════════════════

if role == "Patient":
    sd = st.session_state.get("selected_doctor_email")
    if sd:
        st.sidebar.caption(f"Chat doctor: {sd}")
    if st.sidebar.button("🩺 Browse doctors", use_container_width=True):
        st.session_state["show_chat"] = False
        st.rerun()
    if st.sidebar.button("💬 Chat with Doctor", use_container_width=True):
        st.session_state["show_chat"] = True
        st.rerun()

elif role == "Doctor":
    if st.sidebar.button("💬 View Patient Messages", use_container_width=True):
        st.session_state["show_chat"] = True

# Initialize chat state
if "show_chat" not in st.session_state:
    st.session_state["show_chat"] = False

# ═══════════════════════════════════════════════════════════════════
# PATIENT: DOCTOR DIRECTORY & PROFILE (after login)
# ═══════════════════════════════════════════════════════════════════

if role == "Patient" and not st.session_state.get("show_chat"):
    patient_doctor_directory_ui()
    st.divider()

# ═══════════════════════════════════════════════════════════════════
# ADMIN DASHBOARD
# ═══════════════════════════════════════════════════════════════════

if role == "Admin":
    admin_dashboard()
    st.divider()

# ═══════════════════════════════════════════════════════════════════
# CHAT DISPLAY (IF OPENED)
# ═══════════════════════════════════════════════════════════════════

if st.session_state.get("show_chat", False):
    if st.button("← Back to Predictions"):
        st.session_state["show_chat"] = False
        st.rerun()
    
    st.divider()
    
    if role == "Patient":
        patient_chat_ui()
    elif role == "Doctor":
        doctor_chat_ui()
    
    st.stop()

# ═══════════════════════════════════════════════════════════════════
# PREDICTION TABS
# ═══════════════════════════════════════════════════════════════════

if role == "Admin":
    tabs = st.tabs(["🧪 Clinical Prediction", "🖼 DXA Image", "📋 All Predictions"])
elif role == "Doctor":
    tabs = st.tabs(["🧪 Clinical Prediction", "🖼 DXA Image", "👥 Patient Records"])
else:  # Patient
    tabs = st.tabs(["🧪 Clinical Prediction", "🖼 DXA Image", "📜 My History"])

# ─────────────────────────────────────────────────────────────────────
# TAB 1: CLINICAL PREDICTION
# ─────────────────────────────────────────────────────────────────────

with tabs[0]:

    st.subheader("Enter Clinical Measurements")
    
    if role == "Admin":
        model_name = st.selectbox("Choose Model ⚙️ (Admin Only)", list(models_dict.keys()))
    else:
        model_name = "LightGBM" if "LightGBM" in models_dict else list(models_dict.keys())[0]
    
    model = models_dict[model_name]

    col1, col2 = st.columns(2)

    with col1:
        spine_bmd = st.number_input("SPINE_BMD", value=1.00, min_value=0.0, step=0.01, key="spb")
        spine_tscore = st.number_input("SPINE_TSCORE", value=-1.0, step=0.01, key="sts")
        hip_bmd = st.number_input("HIP_BMD", value=0.95, min_value=0.0, step=0.01, key="hpd")
        hip_tscore = st.number_input("HIP_TSCORE", value=-1.2, step=0.01, key="hts")
        hipneck_bmd = st.number_input("HIPNECK_BMD", value=0.80, min_value=0.0, step=0.01, key="hnb")

    with col2:
        hipneck_tscore = st.number_input("HIPNECK_TSCORE", value=-1.5, step=0.01, key="hnt")
        height = st.number_input("HEIGHT (cm)", value=160.0, step=0.01, key="ht")
        age_group = st.number_input("AGE_GROUP mid", value=60.0, step=0.01, key="ag")
        birthdate_group = st.number_input("BIRTHDATE_GROUP mid", value=1960.0, step=0.01, key="bdg")
        menopause_year_group = st.number_input("MENOPAUSE_YEAR_GROUP", value=50.0, step=0.01, key="myg")

    X = np.array([[spine_bmd, spine_tscore, hip_bmd, hip_tscore,
                   hipneck_bmd, hipneck_tscore, height,
                   age_group, birthdate_group, menopause_year_group]])

    if st.button("🔍 Predict Clinical Result"):
        try:
            if model_name in ["SVM", "MLP"] and scaler is not None:
                X_in = scaler.transform(X)
            elif model_name == "LightGBM":
                X_in = pd.DataFrame(X, columns=CLINICAL_FEATURES)
            else:
                X_in = X

            if model_name == "LightGBM":
                prob = model.predict(X_in)
                idx = np.argmax(prob)
            elif model_name == "MLP":
                prob = model.predict(X_in)
                idx = np.argmax(prob)
            else:
                if hasattr(model, "predict_proba"):
                    prob = model.predict_proba(X_in)
                    idx = np.argmax(prob)
                else:
                    idx = model.predict(X_in)[0]
                    prob = np.zeros((1, len(CLASS_NAMES)))
                    prob[0, int(idx)] = 1.0

            label = CLASS_NAMES[int(idx)]
            max_prob = float(np.max(prob[0]))
            
            # Save to database
            user_email = st.session_state.get("user_email", "")
            if user_email:
                save_prediction(user_email, label, max_prob, model_name)
            
            # ─── STYLED RESULT CARD ───
            result_class = "result-normal" if label == "Normal" else "result-osteopenia" if label == "Osteopenia" else "result-osteoporosis"
            result_emoji = "🟢" if label == "Normal" else "🟡" if label == "Osteopenia" else "🔴"
            result_color = "#22c55e" if label == "Normal" else "#f59e0b" if label == "Osteopenia" else "#ef4444"
            
            st.markdown(f"""
            <div class="result-card {result_class} animate-in">
                <div class="result-label" style="color:{result_color};">{result_emoji} {label}</div>
                <div class="result-confidence">Confidence: {max_prob*100:.1f}% — Model: {model_name}</div>
            </div>
            """, unsafe_allow_html=True)

            # ─── ANIMATED PROBABILITY BARS ───
            st.markdown('<div class="glass-card animate-in" style="padding:1.5rem;">', unsafe_allow_html=True)
            st.markdown("<h4 style='color:#e2e8f0; margin-bottom:1rem;'>📊 Probability Distribution</h4>", unsafe_allow_html=True)
            for cls, p in zip(CLASS_NAMES, prob[0]):
                bar_class = "prob-bar-normal" if cls == "Normal" else "prob-bar-osteopenia" if cls == "Osteopenia" else "prob-bar-osteoporosis"
                width = max(p * 100, 2)
                st.markdown(f"""
                <div style="display:flex; align-items:center; margin:6px 0;">
                    <span style="width:120px; color:#94a3b8; font-size:0.85rem; font-weight:500;">{cls}</span>
                    <div class="prob-bar-container" style="flex:1;">
                        <div class="prob-bar {bar_class}" style="width:{width}%;">{p*100:.1f}%</div>
                    </div>
                </div>
                """, unsafe_allow_html=True)
            st.markdown('</div>', unsafe_allow_html=True)

            # ─── HEALTH GUIDANCE ───
            st.markdown('<div class="glass-card animate-in" style="padding:1.5rem; margin-top:1rem;">', unsafe_allow_html=True)
            st.markdown("<h4 style='color:#e2e8f0;'>🩺 Personalized Health Guidance</h4>", unsafe_allow_html=True)

            if label == "Normal":
                st.markdown(f"""
                <div style="color:#86efac; font-weight:600; margin:0.5rem 0;">🟢 Bone Status: Normal — Low Risk</div>
                <ul style="color:#94a3b8; line-height:2;">
                    <li>Maintain active lifestyle — walking, yoga, swimming</li>
                    <li>Daily sunlight for 20 minutes (Vitamin D)</li>
                    <li>Calcium-rich foods — milk, ragi, eggs, leafy greens</li>
                    <li>Limit tea/coffee & avoid smoking</li>
                </ul>
                <div style="color:#64748b; font-size:0.85rem; margin-top:0.5rem;">📌 Follow-up: Bone health check every 1–2 years</div>
                """, unsafe_allow_html=True)
            elif label == "Osteopenia":
                st.markdown(f"""
                <div style="color:#fbbf24; font-weight:600; margin:0.5rem 0;">🟡 Bone Status: Osteopenia — Medium Risk</div>
                <ul style="color:#94a3b8; line-height:2;">
                    <li>Strength training & weight-bearing exercises</li>
                    <li>Calcium + Vitamin D supplements (consult doctor)</li>
                    <li>Increase protein intake</li>
                    <li>Avoid carbonated drinks like cola</li>
                </ul>
                <div style="color:#64748b; font-size:0.85rem; margin-top:0.5rem;">🏠 Safety: Anti-slip mats • Proper footwear • Avoid sudden bending</div>
                <div style="color:#64748b; font-size:0.85rem;">📌 Follow-up: Bone scan every 12 months</div>
                """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div style="color:#f87171; font-weight:600; margin:0.5rem 0;">🔴 Bone Status: Osteoporosis — High Fracture Risk</div>
                <ul style="color:#94a3b8; line-height:2;">
                    <li><strong style="color:#f87171;">⚡ Urgent medical consultation needed!</strong></li>
                    <li>Treatment: Bisphosphonates / Denosumab / Teriparatide</li>
                    <li>Calcium + Vitamin D supplementation</li>
                    <li>Physiotherapy for balance & posture</li>
                </ul>
                <div style="color:#64748b; font-size:0.85rem; margin-top:0.5rem;">🚫 Avoid: Running, jumping, heavy lifting, slippery surfaces</div>
                """, unsafe_allow_html=True)

            st.markdown('</div>', unsafe_allow_html=True)

            st.markdown("""
            <div style="text-align:center; margin-top:1rem; padding:0.8rem; border-radius:12px; background:rgba(255,255,255,0.03); border:1px solid rgba(124,58,237,0.1);">
                <span style="color:#64748b; font-size:0.85rem;">⚠️ AI assists in decision-making — Final confirmation by a qualified doctor is mandatory.</span>
            </div>
            """, unsafe_allow_html=True)

        except Exception as e:
            st.error(f"Error: {e}")


# ─────────────────────────────────────────────────────────────────────
# TAB 2: DXA IMAGE PREDICTION
# ─────────────────────────────────────────────────────────────────────

with tabs[1]:
    st.subheader("Upload DXA Image")
    
    img_file = st.file_uploader("Upload DXA Image", type=["jpg", "jpeg", "png"], key="img")
    
    if img_file:
        img = Image.open(img_file).convert("RGB")
        st.image(img, width=220, caption="Uploaded Image")
        
        if st.button("🧠 Predict from Image"):
            if cnn_model is None:
                st.error("❌ CNN Model not found!")
            else:
                try:
                    img_resized = img.resize((224, 224))
                    img_array = np.array(img_resized, dtype=np.float32) / 255.0
                    img_array = 1.0 - img_array
                    arr = np.expand_dims(img_array, axis=0)
                    
                    preds = cnn_model.predict(arr, verbose=0)
                    idx = np.argmax(preds)
                    label = CLASS_NAMES[int(idx)]
                    confidence = float(np.max(preds[0]))
                    
                    # Save to database
                    user_email = st.session_state.get("user_email", "")
                    if user_email:
                        save_prediction(user_email, label, confidence, "CNN_DXA")
                    
                    # ─── STYLED DXA RESULT ───
                    result_class = "result-normal" if label == "Normal" else "result-osteopenia" if label == "Osteopenia" else "result-osteoporosis"
                    result_emoji = "🟢" if label == "Normal" else "🟡" if label == "Osteopenia" else "🔴"
                    result_color = "#22c55e" if label == "Normal" else "#f59e0b" if label == "Osteopenia" else "#ef4444"
                    
                    st.markdown(f"""
                    <div class="result-card {result_class} animate-in">
                        <div class="result-label" style="color:{result_color};">{result_emoji} {label}</div>
                        <div class="result-confidence">Confidence: {confidence*100:.1f}% — Model: CNN DXA</div>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    st.markdown('<div class="glass-card animate-in" style="padding:1.5rem;">', unsafe_allow_html=True)
                    st.markdown("<h4 style='color:#e2e8f0; margin-bottom:1rem;'>📊 CNN Confidence Scores</h4>", unsafe_allow_html=True)
                    for cls, p in zip(CLASS_NAMES, preds[0]):
                        bar_class = "prob-bar-normal" if cls == "Normal" else "prob-bar-osteopenia" if cls == "Osteopenia" else "prob-bar-osteoporosis"
                        width = max(p * 100, 2)
                        st.markdown(f"""
                        <div style="display:flex; align-items:center; margin:6px 0;">
                            <span style="width:120px; color:#94a3b8; font-size:0.85rem; font-weight:500;">{cls}</span>
                            <div class="prob-bar-container" style="flex:1;">
                                <div class="prob-bar {bar_class}" style="width:{width}%;">{p*100:.1f}%</div>
                            </div>
                        </div>
                        """, unsafe_allow_html=True)
                    st.markdown('</div>', unsafe_allow_html=True)
                    
                    guidance_text = {
                        "Normal": ("🟢", "#86efac", "Healthy bones — Maintain balanced nutrition & regular exercise."),
                        "Osteopenia": ("🟡", "#fbbf24", "Bone weakness detected — Follow diet + exercise precautions. Consult doctor."),
                        "Osteoporosis": ("🔴", "#f87171", "Significant bone loss — Consult an orthopedic specialist immediately.")
                    }
                    emoji, color, text = guidance_text.get(label, ("ℹ️", "#94a3b8", ""))
                    st.markdown(f"""
                    <div class="glass-card animate-in" style="padding:1.2rem; margin-top:1rem;">
                        <span style="color:{color}; font-weight:600;">{emoji} {text}</span>
                    </div>
                    """, unsafe_allow_html=True)
                
                except Exception as e:
                    st.error(f"❌ Prediction error: {str(e)}")

# ─────────────────────────────────────────────────────────────────────
# TAB 3: ROLE-BASED FEATURES
# ─────────────────────────────────────────────────────────────────────

with tabs[2]:
    if role == "Patient":
        patient_history()
    elif role == "Doctor":
        doctor_view()
    else:  # Admin
        st.subheader("🔍 All Predictions")
        conn = sqlite3.connect('app.db')
        c = conn.cursor()
        c.execute("""SELECT user_email, result, probability, model_used, created_at 
                     FROM predictions ORDER BY created_at DESC LIMIT 50""")
        all_preds = c.fetchall()
        conn.close()
        
        if all_preds:
            df = pd.DataFrame(all_preds, columns=['User', 'Result', 'Prob', 'Model', 'Date'])
            df['Prob'] = df['Prob'].apply(lambda x: f"{x*100:.2f}%")
            st.dataframe(df, use_container_width=True)
        else:
            st.info("No predictions yet")
            
        st.divider()
        st.subheader("👨‍⚕️ Doctor Management System")
        
        doc_tabs = st.tabs(["➕ Add Doctor", "✏️ Edit Doctor", "🗑️ Delete Doctor"])
        
        # --- ADD DOCTOR ---
        with doc_tabs[0]:
            with st.form("add_doctor_form", clear_on_submit=True):
                st.markdown("#### New Doctor Profile")
                colA, colB = st.columns(2)
                with colA:
                    new_name = st.text_input("Full Name*")
                    new_email = st.text_input("Email Address*")
                    new_pass = st.text_input("Temporary Password*", type="password")
                    new_spec = st.text_input("Specialization")
                    new_exp = st.text_input("Years of Experience")
                with colB:
                    new_hosp = st.text_input("Hospital / Clinic")
                    new_phone = st.text_input("Phone Number")
                    new_lic = st.text_input("License Number*")
                    new_photo = st.file_uploader("Profile Photo (.jpg, .png)", type=["jpg", "jpeg", "png"])
                    new_cert = st.file_uploader("Medical Certificate (.jpg, .png)", type=["jpg", "jpeg", "png"])
                
                submitted = st.form_submit_button("✅ Add Doctor")
                if submitted:
                    if not new_name or not new_email or not new_pass or not new_lic:
                        st.error("Please fill in all mandatory fields (*)")
                    else:
                        conn = sqlite3.connect('app.db')
                        c = conn.cursor()
                        # Check if email exists
                        c.execute("SELECT 1 FROM users WHERE email=?", (new_email.lower().strip(),))
                        if c.fetchone():
                            st.error("Email already exists!")
                        else:
                            # Save files
                            photo_path = ""
                            cert_path = ""
                            if new_photo:
                                ext = new_photo.name.split(".")[-1]
                                photo_path = os.path.join("assets", "doctors", "photos", f"{uuid.uuid4().hex}.{ext}")
                                with open(photo_path, "wb") as f:
                                    f.write(new_photo.getbuffer())
                            if new_cert:
                                ext = new_cert.name.split(".")[-1]
                                cert_path = os.path.join("assets", "doctors", "certificates", f"{uuid.uuid4().hex}.{ext}")
                                with open(cert_path, "wb") as f:
                                    f.write(new_cert.getbuffer())
                            
                            # Insert into users
                            hashed_pw = bcrypt.hashpw(new_pass.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
                            c.execute("INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, 'Doctor')", 
                                      (new_name, new_email.lower().strip(), hashed_pw))
                            
                            # Insert into doctors
                            c.execute("""INSERT INTO doctors (name, email, specialization, experience, hospital, phone, license_no, photo, certificate)
                                         VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""", 
                                      (new_name, new_email.lower().strip(), new_spec, new_exp, new_hosp, new_phone, new_lic, photo_path, cert_path))
                            conn.commit()
                            st.success(f"Successfully added Dr. {new_name}!")
                        conn.close()

        # --- EDIT DOCTOR ---
        with doc_tabs[1]:
            conn = sqlite3.connect('app.db')
            c = conn.cursor()
            c.execute("SELECT email, name FROM users WHERE role='Doctor'")
            all_docs = c.fetchall()
            conn.close()
            
            if all_docs:
                doc_dict = {f"{d[1]} ({d[0]})": d[0] for d in all_docs}
                edit_sel = st.selectbox("Select Doctor to Edit", list(doc_dict.keys()), key="edit_sel")
                sel_email = doc_dict[edit_sel]
                
                conn = sqlite3.connect('app.db')
                c = conn.cursor()
                c.execute("SELECT name, specialization, experience, hospital, phone, license_no FROM doctors WHERE email=?", (sel_email,))
                doc_data = c.fetchone()
                conn.close()
                
                if doc_data:
                    with st.form("edit_doctor_form"):
                        st.markdown(f"#### Editing {doc_data[0]}")
                        ecolA, ecolB = st.columns(2)
                        with ecolA:
                            e_name = st.text_input("Name", value=doc_data[0])
                            e_spec = st.text_input("Specialization", value=doc_data[1] or "")
                            e_exp = st.text_input("Experience", value=doc_data[2] or "")
                        with ecolB:
                            e_hosp = st.text_input("Hospital", value=doc_data[3] or "")
                            e_phone = st.text_input("Phone", value=doc_data[4] or "")
                            e_lic = st.text_input("License", value=doc_data[5] or "")
                        
                        st.markdown("*(To update photo or certificate, delete and re-add the doctor for now)*")
                        
                        if st.form_submit_button("💾 Save Changes"):
                            conn = sqlite3.connect('app.db')
                            c = conn.cursor()
                            c.execute("""UPDATE doctors SET name=?, specialization=?, experience=?, hospital=?, phone=?, license_no=? WHERE email=?""",
                                      (e_name, e_spec, e_exp, e_hosp, e_phone, e_lic, sel_email))
                            c.execute("UPDATE users SET name=? WHERE email=?", (e_name, sel_email))
                            conn.commit()
                            conn.close()
                            st.success("Doctor updated successfully!")
                            st.rerun()
            else:
                st.info("No doctors found.")

        # --- DELETE DOCTOR ---
        with doc_tabs[2]:
            if all_docs:
                del_sel = st.selectbox("Select Doctor to Delete", list(doc_dict.keys()), key="del_sel")
                del_email = doc_dict[del_sel]
                
                st.warning(f"Are you sure you want to permanently delete **{del_sel}**? This cannot be undone.")
                if st.button("🗑️ Yes, Delete Doctor", type="primary"):
                    conn = sqlite3.connect('app.db')
                    c = conn.cursor()
                    # Optional: fetch paths to delete files if needed
                    c.execute("DELETE FROM doctors WHERE email=?", (del_email,))
                    c.execute("DELETE FROM users WHERE email=? AND role='Doctor'", (del_email,))
                    conn.commit()
                    conn.close()
                    st.success("Doctor deleted.")
                    st.rerun()
            else:
                st.info("No doctors found.")
