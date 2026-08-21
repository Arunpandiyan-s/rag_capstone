#!/usr/bin/env bash
set -e

# Navigate to project directory
cd "$(dirname "$0")"

# 1. Check for Python 3.11 or Python 3
if command -v python3.11 >/dev/null 2>&1; then
    PYTHON_CMD="python3.11"
elif command -v python3 >/dev/null 2>&1; then
    PYTHON_CMD="python3"
else
    echo "Error: Python 3 is not installed or not in PATH."
    exit 1
fi

# 2. Re-create or setup virtual environment if missing or broken
if [ ! -d "venv" ] || [ ! -f "venv/bin/python" ] || ! venv/bin/python --version >/dev/null 2>&1; then
    echo "Creating virtual environment using $PYTHON_CMD..."
    rm -rf venv
    $PYTHON_CMD -m venv venv
    source venv/bin/activate
    echo "Installing requirements..."
    pip install --upgrade pip
    pip install -r requirements.txt
else
    source venv/bin/activate
fi

# 3. Check for .env file
if [ ! -f ".env" ] && [ -f ".env.example" ]; then
    echo "Copying .env.example to .env..."
    cp .env.example .env
    echo "WARNING: Remember to set your GOOGLE_API_KEY in .env"
fi

# 4. Run FastAPI backend server
echo "Starting Agentic RAG backend server..."
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
