# HelpDesk Bot - Unit Tests

This directory contains unit tests for the HelpDesk Telegram bot.

## Running Tests

### Option 1: Using the test runner script
```bash
./run_tests.sh
```

### Option 2: Manual execution
```bash
# Activate virtual environment
source venv/bin/activate

# Run tests
python -m pytest bot/test_bot.py -v

# Deactivate
deactivate
```

## Test Coverage

The unit tests cover the following functionality:

### Translation System (`t()` function)
- Default English translations
- User-specific language settings (EN/RU/UZ)
- String formatting with parameters
- Fallback for missing translation keys

### Phone Number Extraction (`extract_phone()` function)
- International phone numbers (+998, +1, etc.)
- Local phone numbers (7-14 digits)
- No phone number found cases

### Keyboard Generation Functions
- `lang_kb()`: Language selection keyboard
- `contact_kb()`: Contact sharing keyboard with share, manual entry, and skip options
- `menu_kb()`: Main menu keyboard
- `cancel_kb()`: Cancel operation keyboard
- `resolution_kb()`: Ticket resolution feedback keyboard

### Integration Tests
- User language persistence
- Keyboard generation with different languages

## Test Results

All 14 tests should pass:

```
============================== 14 passed in 0.73s ==============================
```

## Dependencies

Tests require:
- pytest
- pytest-asyncio
- aiogram
- python-dotenv
- httpx

Install with:
```bash
pip install pytest pytest-asyncio aiogram python-dotenv httpx
```

Or use the virtual environment setup:
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```