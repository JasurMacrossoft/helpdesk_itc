#!/bin/bash
# Test runner script for the HelpDesk bot

cd "$(dirname "$0")"

# Activate virtual environment if it exists
if [ -d "venv" ]; then
    source venv/bin/activate
fi

# Run tests
python -m pytest bot/test_bot.py -v

# Deactivate virtual environment
if [ -d "venv" ]; then
    deactivate
fi