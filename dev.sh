#!/bin/bash
# Start backend and Tauri dev server together
# Usage: ./dev.sh

trap 'kill 0' EXIT

echo "Starting Python backend..."
backend/.venv/bin/python backend/main.py &

echo "Starting Tauri dev server..."
npx tauri dev 2>&1 &

wait
