#!/bin/bash
# Installation and setup script for Chat System

echo "🚀 Setting up Chat System..."
echo ""

# Check Python is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 not found. Please install Python 3.8+"
    exit 1
fi

echo "✅ Python found: $(python3 --version)"
echo ""

# Check if in correct directory
if [ ! -f "app2.py" ]; then
    echo "❌ run this script from the code directory"
    echo "📍 Expected: /home/yash/25CSEC10/code/"
    exit 1
fi

echo "✅ Correct directory found"
echo ""

# Install Flask
echo "📦 Installing Flask and dependencies..."
pip install flask flask-cors

echo ""
echo "✅ Installation complete!"
echo ""
echo "═══════════════════════════════════════════"
echo "🎯 NEXT STEPS"
echo "═══════════════════════════════════════════"
echo ""
echo "1️⃣  Terminal 1 - Start Flask Backend:"
echo "   python chat_app.py"
echo ""
echo "2️⃣  Terminal 2 - Start Streamlit:"
echo "   streamlit run app2.py"
echo ""
echo "3️⃣  Then:"
echo "   • Open http://localhost:8501 in browser"
echo "   • Login with doctor@gmail.com"
echo "   • Click 'Chat with Doctor' button"
echo ""
echo "📖 For detailed setup, read START_CHAT_SYSTEM.md"
echo ""
echo "═══════════════════════════════════════════"
