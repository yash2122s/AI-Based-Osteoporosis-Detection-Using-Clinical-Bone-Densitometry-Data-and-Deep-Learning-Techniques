import streamlit as st

st.set_page_config(page_title="Login", layout="wide", initial_sidebar_state="collapsed")

st.markdown("""
<style>
    * {
        margin: 0;
        padding: 0;
        box-sizing: border-box;
    }

    body, html, .stApp {
        width: 100%;
        height: 100vh;
        background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', 'Oxygen', 'Ubuntu', 'Cantarell', sans-serif;
    }

    .stApp {
        display: flex;
        align-items: center;
        justify-content: center;
    }

    [data-testid="stAppViewContainer"] {
        padding: 0;
        min-height: 100vh;
        display: flex;
        align-items: center;
        justify-content: center;
    }

    [data-testid="stHeader"] {
        display: none;
    }

    footer {
        display: none;
    }

    .login-container {
        width: 100%;
        padding: 20px;
        display: flex;
        justify-content: center;
        align-items: center;
        min-height: 100vh;
    }

    .cards-wrapper {
        display: flex;
        gap: 32px;
        justify-content: center;
        align-items: stretch;
        flex-wrap: wrap;
        width: 100%;
        max-width: 1000px;
    }

    .login-card {
        background: #ffffff;
        border-radius: 16px;
        box-shadow: 0 20px 60px rgba(0, 0, 0, 0.15);
        overflow: hidden;
        width: 100%;
        max-width: 420px;
        display: flex;
        flex-direction: column;
        height: 100%;
        min-height: 580px;
    }

    .card-header {
        padding: 24px;
        color: #ffffff;
        font-size: 1.4rem;
        font-weight: 700;
        text-align: center;
        border-radius: 16px 16px 0 0;
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 12px;
        min-height: 80px;
    }

    .card-header.admin {
        background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
    }

    .card-header.patient {
        background: linear-gradient(135deg, #7c3aed 0%, #9333ea 100%);
    }

    .card-body {
        padding: 32px 28px;
        flex: 1;
        display: flex;
        flex-direction: column;
    }

    .card-title {
        font-size: 1.25rem;
        font-weight: 700;
        color: #1f2937;
        margin-bottom: 8px;
    }

    .card-subtitle {
        font-size: 0.9rem;
        color: #6b7280;
        margin-bottom: 24px;
        line-height: 1.4;
    }

    .form-group {
        margin-bottom: 18px;
    }

    .form-label {
        display: block;
        font-size: 0.9rem;
        font-weight: 600;
        color: #374151;
        margin-bottom: 8px;
    }

    .input-wrapper {
        position: relative;
        display: flex;
        align-items: center;
    }

    .stTextInput > div > div > input {
        width: 100% !important;
        padding: 12px 16px !important;
        border: 1.5px solid #e5e7eb !important;
        border-radius: 10px !important;
        font-size: 0.95rem !important;
        background-color: #f9fafb !important;
        color: #1f2937 !important;
        transition: all 0.3s ease !important;
    }

    .stTextInput > div > div > input::placeholder {
        color: #9ca3af !important;
    }

    .stTextInput > div > div > input:focus {
        border-color: #3b82f6 !important;
        background-color: #ffffff !important;
        box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1) !important;
        outline: none !important;
    }

    .password-toggle {
        position: absolute;
        right: 12px;
        cursor: pointer;
        font-size: 1.2rem;
        color: #9ca3af;
        background: none;
        border: none;
        padding: 4px;
        display: flex;
        align-items: center;
        justify-content: center;
    }

    .stCheckbox {
        margin: 20px 0 !important;
    }

    .stCheckbox > label {
        font-size: 0.9rem !important;
        color: #374151 !important;
        cursor: pointer !important;
        display: flex !important;
        align-items: center !important;
    }

    .stCheckbox > label > input[type="checkbox"] {
        cursor: pointer !important;
        width: 18px !important;
        height: 18px !important;
    }

    .login-button {
        width: 100% !important;
        padding: 14px 16px !important;
        border-radius: 10px !important;
        font-weight: 700 !important;
        font-size: 0.95rem !important;
        border: none !important;
        cursor: pointer !important;
        transition: all 0.3s ease !important;
        margin-top: 8px !important;
        color: #ffffff !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        gap: 10px !important;
    }

    .login-button.admin {
        background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%) !important;
        box-shadow: 0 10px 25px rgba(59, 130, 246, 0.3) !important;
    }

    .login-button.admin:hover {
        transform: translateY(-2px) !important;
        box-shadow: 0 15px 35px rgba(59, 130, 246, 0.4) !important;
    }

    .login-button.patient {
        background: linear-gradient(135deg, #7c3aed 0%, #9333ea 100%) !important;
        box-shadow: 0 10px 25px rgba(124, 58, 237, 0.3) !important;
    }

    .login-button.patient:hover {
        transform: translateY(-2px) !important;
        box-shadow: 0 15px 35px rgba(124, 58, 237, 0.4) !important;
    }

    .stButton > button {
        width: 100% !important;
    }

    .icon {
        font-size: 1.2rem;
    }

    @media (max-width: 900px) {
        .cards-wrapper {
            gap: 20px;
        }

        .login-card {
            min-height: 540px;
        }

        .card-body {
            padding: 28px 24px;
        }
    }

    @media (max-width: 500px) {
        .login-container {
            padding: 16px;
        }

        .cards-wrapper {
            gap: 16px;
        }

        .login-card {
            max-width: none;
            min-height: 520px;
        }

        .card-header {
            padding: 20px;
            font-size: 1.2rem;
            min-height: 70px;
        }

        .card-body {
            padding: 24px 20px;
        }

        .card-title {
            font-size: 1.1rem;
        }
    }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="login-container">', unsafe_allow_html=True)
st.markdown('<div class="cards-wrapper">', unsafe_allow_html=True)

col1, col2 = st.columns(2, gap="large")

# ─── ADMIN / DOCTOR CARD ───
with col1:
    st.markdown('''
    <div class="login-card">
        <div class="card-header admin">
            <span class="icon">👨‍⚕️</span>
            <span>Admin / Doctor Login</span>
        </div>
        <div class="card-body">
            <div class="card-title">Admin / Doctor Login</div>
            <div class="card-subtitle">Use your administrator or doctor credentials to access the dashboard.</div>
    ''', unsafe_allow_html=True)

    admin_email = st.text_input(
        label="Email",
        placeholder="Enter your email",
        key="admin_email",
        label_visibility="collapsed"
    )

    admin_password = st.text_input(
        label="Password",
        type="password",
        placeholder="Enter your password",
        key="admin_password",
        label_visibility="collapsed"
    )

    admin_remember = st.checkbox("Remember me", key="admin_remember")

    if st.button("👁️ Login as Admin/Doctor", key="btn_admin", use_container_width=True):
        if admin_email and admin_password:
            st.success("✓ Admin login successful!")
        else:
            st.error("❌ Please enter email and password")

    st.markdown('''
        </div>
    </div>
    ''', unsafe_allow_html=True)

# ─── USER LOGIN CARD ───
with col2:
    st.markdown('''
    <div class="login-card">
        <div class="card-header patient">
            <span class="icon">👤</span>
            <span>User Login</span>
        </div>
        <div class="card-body">
            <div class="card-title">User Login</div>
            <div class="card-subtitle">Use your user credentials to access your risk report.</div>
    ''', unsafe_allow_html=True)

    patient_email = st.text_input(
        label="Email",
        placeholder="Enter your email",
        key="patient_email",
        label_visibility="collapsed"
    )

    patient_password = st.text_input(
        label="Password",
        type="password",
        placeholder="Enter your password",
        key="patient_password",
        label_visibility="collapsed"
    )

    patient_remember = st.checkbox("Remember me", key="patient_remember")

    if st.button("👤 Login as User", key="btn_patient", use_container_width=True):
        if patient_email and patient_password:
            st.success("✓ User login successful!")
        else:
            st.error("❌ Please enter email and password")

    st.markdown('''
        </div>
    </div>
    ''', unsafe_allow_html=True)

st.markdown('</div></div>', unsafe_allow_html=True)
