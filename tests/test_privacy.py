from swiggy_assistant.privacy import find_phone_masked, mask_text


def test_masks_card_otp_and_phone():
    text = "My OTP is 482913, card 4111 1111 1111 1111, call me on 9123456780."
    masked = mask_text(text)
    assert "482913" not in masked
    assert "4111 1111 1111 1111" not in masked
    assert "9123456780" not in masked
    assert "[REDACTED OTP]" in masked
    assert "[CARD ENDING 1111]" in masked
    assert "XXXXXX6780" in masked


def test_order_ids_and_amounts_are_not_masked():
    text = "Order 88120045 cost INR 4,500"
    assert mask_text(text) == text


def test_password_is_redacted():
    assert "hunter2" not in mask_text("my password is hunter2")


def test_find_phone_masked():
    assert find_phone_masked("reach me at +91 9876543210") == "XXXXXX3210"
    assert find_phone_masked("no phone here") is None


def test_choose_model_prefers_stable_full_flash():
    from swiggy_assistant.llm import choose_model

    names = ["gemini-3.5-flash-lite", "gemini-3.6-flash", "gemini-3.6-flash-preview-05", "gemini-3.6-pro",
             "gemini-3.6-flash-image", "text-embedding-004", "gemma-3-27b-it"]
    assert choose_model(names) == "gemini-3.6-flash"
    assert choose_model(["gemini-3.5-flash-lite"]) == "gemini-3.5-flash-lite"
    assert choose_model(["text-embedding-004"]) is None
