#!/bin/bash
# Startup script for BookWyrm Research Library

# Activate virtual environment
if [ -d "venv" ]; then
    source venv/bin/activate
fi

# Run the FastAPI server
cd backend
python3 main.py
