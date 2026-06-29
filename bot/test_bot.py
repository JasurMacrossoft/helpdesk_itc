import pytest
from unittest.mock import Mock, AsyncMock
from bot.bot import (
    t, extract_phone, lang_kb, contact_kb, menu_kb, cancel_kb, resolution_kb,
    STRINGS, user_lang
)


class TestTranslation:
    """Test translation function t()"""

    def test_translation_english_default(self):
        """Test default English translation"""
        chat_id = 123
        assert t(chat_id, "welcome") == STRINGS["en"]["welcome"]
        assert t(chat_id, "btn_new_ticket") == STRINGS["en"]["btn_new_ticket"]

    def test_translation_with_user_language(self):
        """Test translation with user-set language"""
        chat_id = 456
        user_lang[chat_id] = "ru"
        assert t(chat_id, "welcome") == STRINGS["ru"]["welcome"]
        assert t(chat_id, "btn_new_ticket") == STRINGS["ru"]["btn_new_ticket"]

        # Test Uzbek
        user_lang[chat_id] = "uz"
        assert t(chat_id, "welcome") == STRINGS["uz"]["welcome"]
        assert t(chat_id, "btn_new_ticket") == STRINGS["uz"]["btn_new_ticket"]

        # Clean up
        del user_lang[chat_id]

    def test_translation_with_formatting(self):
        """Test translation with string formatting"""
        chat_id = 789
        assert t(chat_id, "ticket_created", num="123") == STRINGS["en"]["ticket_created"].format(num="123")
        assert t(chat_id, "ticket_info", num="456", is_name="Test System", status="open", date="2024-01-01", desc="Test desc") == \
               STRINGS["en"]["ticket_info"].format(num="456", is_name="Test System", status="open", date="2024-01-01", desc="Test desc")

    def test_translation_missing_key(self):
        """Test fallback for missing translation key"""
        chat_id = 999
        assert t(chat_id, "nonexistent_key") == "nonexistent_key"


class TestPhoneExtraction:
    """Test phone number extraction function"""

    def test_extract_international_phone(self):
        """Test extraction of international phone numbers"""
        assert extract_phone("+998901234567") == "+998901234567"
        assert extract_phone("My phone is +1234567890") == "+1234567890"
        assert extract_phone("+1-555-123-4567") == ""  # Regex requires continuous digits after country code

    def test_extract_local_phone(self):
        """Test extraction of local phone numbers"""
        assert extract_phone("901234567") == "901234567"
        assert extract_phone("Call me at 1234567890 please") == "1234567890"
        assert extract_phone("1234567") == "1234567"

    def test_extract_no_phone(self):
        """Test when no phone number is found"""
        assert extract_phone("No phone here") == ""
        assert extract_phone("") == ""
        assert extract_phone("abc123") == ""  # Too short for local format


class TestKeyboards:
    """Test keyboard generation functions"""

    def test_lang_kb_structure(self):
        """Test language selection keyboard structure"""
        kb = lang_kb()
        assert kb.inline_keyboard
        assert len(kb.inline_keyboard) == 1
        assert len(kb.inline_keyboard[0]) == 3

        # Check button texts and callback data
        buttons = kb.inline_keyboard[0]
        assert buttons[0].text == "🇬🇧 English"
        assert buttons[0].callback_data == "lang:en"
        assert buttons[1].text == "🇷🇺 Русский"
        assert buttons[1].callback_data == "lang:ru"
        assert buttons[2].text == "🇺🇿 O'zbek"
        assert buttons[2].callback_data == "lang:uz"

    def test_contact_kb_structure(self):
        """Test contact sharing keyboard structure"""
        kb = contact_kb()
        assert kb.keyboard
        assert len(kb.keyboard) == 3

        # Check buttons
        assert kb.keyboard[0][0].text == "📱 Share My Contact"
        assert kb.keyboard[0][0].request_contact is True
        assert kb.keyboard[1][0].text == "📝 Enter Phone Manually"
        assert kb.keyboard[2][0].text == "⏭️ Skip"

        assert kb.resize_keyboard is True
        assert kb.one_time_keyboard is True

    def test_menu_kb_structure(self):
        """Test main menu keyboard structure"""
        chat_id = 123
        kb = menu_kb(chat_id)
        assert kb.keyboard
        assert len(kb.keyboard) == 2
        assert len(kb.keyboard[0]) == 2  # Two buttons in first row
        assert len(kb.keyboard[1]) == 2  # Two buttons in second row

        assert kb.resize_keyboard is True

    def test_cancel_kb_structure(self):
        """Test cancel keyboard structure"""
        kb = cancel_kb()
        assert kb.keyboard
        assert len(kb.keyboard) == 1
        assert len(kb.keyboard[0]) == 1
        assert kb.keyboard[0][0].text == "❌ Cancel"
        assert kb.resize_keyboard is True

    def test_resolution_kb_structure(self):
        """Test resolution feedback keyboard structure"""
        ticket_id = "ticket123"
        chat_id = 456
        kb = resolution_kb(ticket_id, chat_id)
        assert kb.inline_keyboard
        assert len(kb.inline_keyboard) == 1
        assert len(kb.inline_keyboard[0]) == 2

        buttons = kb.inline_keyboard[0]
        assert buttons[0].callback_data == f"resolved:yes:{ticket_id}"
        assert buttons[1].callback_data == f"resolved:no:{ticket_id}"


class TestIntegration:
    """Integration tests for related functionality"""

    def test_user_lang_persistence(self):
        """Test that user language setting persists"""
        chat_id = 999
        user_lang[chat_id] = "uz"

        # Test that translation uses the set language
        assert t(chat_id, "welcome") == STRINGS["uz"]["welcome"]

        # Clean up
        del user_lang[chat_id]

    def test_keyboard_with_different_languages(self):
        """Test that keyboards work with different languages"""
        # Set user language
        chat_id = 777
        user_lang[chat_id] = "ru"

        kb = menu_kb(chat_id)
        # The keyboard should be generated correctly regardless of language
        assert kb.keyboard
        assert len(kb.keyboard) == 2

        # Clean up
        del user_lang[chat_id]


if __name__ == "__main__":
    pytest.main([__file__])