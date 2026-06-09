# 🦴 OsteoAI: AI-Based Osteoporosis Detection System

Welcome to **OsteoAI**, a cutting-edge, premium web application built to predict and analyze osteoporosis risk using both **Clinical Bone Densitometry Data** and **DXA Imaging**. 

This system features a highly professional glassmorphism UI, a secure multi-role environment (Patient, Doctor, Admin), and a fully dynamic Doctor Management System.

**🚀 Live Demo:** [https://ai-based-osteoporosis-detection-system.streamlit.app/](https://ai-based-osteoporosis-detection-system.streamlit.app/)

---

## ✨ Key Features

### 🧠 Dual AI Prediction Models
1. **Clinical Data Analysis**: Input 10+ clinical parameters (Spine BMD, Hip T-Score, Age, Menopause Year, etc.) to get risk predictions (Normal, Osteopenia, Osteoporosis) using classical ML models (LightGBM, XGBoost, Random Forest, SVM).
2. **DXA Scan Image AI**: Upload DXA X-ray images. A built-in Convolutional Neural Network (CNN) analyzes the image to detect bone degradation with confidence scores.

### 👥 Multi-Role Access System
- **Patient Portal**: Patients can take clinical assessments, upload DXA scans, view personalized health guidance, and browse available doctors.
- **Doctor Portal**: Doctors can review patient prediction history, monitor bone health trends, and (coming soon) chat with patients.
- **Admin Portal**: Administrators have full oversight of all platform predictions and control over the Doctor Management System.

### 👨‍⚕️ Dynamic Doctor Management (Admin Only)
A complete CRUD (Create, Read, Update, Delete) module managed via the Streamlit UI:
- **Add Doctors**: Upload profile photos and medical certificates securely (using unique UUIDs).
- **Edit Doctors**: Instantly modify a doctor's specialization, experience, hospital, and license numbers.
- **Delete Doctors**: Cleanly wipe doctors from the database when they leave the clinic.
- *No code changes required—all updates instantly reflect across the platform!*

### 🎨 Premium UI / UX
- **Dark Glassmorphism Theme**: Frosted glass cards, animated gradient typography, and deep navy backgrounds.
- **Interactive Visuals**: Color-coded result cards and animated probability distribution bars.

---

## 🛠️ Technology Stack
- **Frontend / Framework**: [Streamlit](https://streamlit.io/)
- **Backend / DB**: Python 3.11, SQLite (`app.db`)
- **Machine Learning**: Scikit-Learn, LightGBM, XGBoost
- **Deep Learning**: TensorFlow / Keras (CNN for DXA Images)
- **Security**: Bcrypt (Password Hashing)

---

## 🚀 How to Run Locally

### 1. Clone the Repository
```bash
git clone https://github.com/yash2122s/AI-Based-Osteoporosis-Detection-Using-Clinical-Bone-Densitometry-Data-and-Deep-Learning-Techniques.git
cd AI-Based-Osteoporosis-Detection-Using-Clinical-Bone-Densitometry-Data-and-Deep-Learning-Techniques
```

### 2. Set up the Environment
It is recommended to use a virtual environment.
```bash
python -m venv venv
# On Windows:
venv\Scripts\activate
# On Mac/Linux:
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```
*(Note: Uses `tensorflow-cpu` to remain lightweight for cloud deployments).*

### 4. Run the Application
```bash
streamlit run app2.py
```

---

## 🔐 Default Credentials

Upon first run, the system initializes an Admin account.

- **Admin Login**:
  - **Email**: `admin@gmail.com`
  - **Password**: `admin123`

*You can use this account to add doctors and explore the Admin dashboard.*

---

## 📁 Repository Structure
```text
.
├── app2.py                      # Main Streamlit application
├── requirements.txt             # Pinned python dependencies
├── app.db                       # SQLite database (auto-generated)
├── assets/
│   └── doctors/                 # UUID-named uploaded doctor photos & certs
├── models/                      # Pickled ML models (.pkl)
└── osteoporosis_cnn_dxa.h5      # Deep Learning CNN Model (Tracked via Git LFS)
```

---

## ☁️ Deployment
This application is fully optimized for **Streamlit Community Cloud**. 
- Library versions are strictly pinned in `requirements.txt` to prevent `.pkl` loading errors.
- `tensorflow-cpu` is utilized to stay under the 1GB RAM cloud limit.
- Heavy model loading is wrapped in `try/except` blocks to ensure platform resilience.

---

*Disclaimer: This tool is designed to assist medical professionals and patients by providing AI-driven insights. It is not a replacement for professional medical diagnosis. Final confirmation by a certified orthopedic specialist is mandatory.*