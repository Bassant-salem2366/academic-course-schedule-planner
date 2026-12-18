import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "src")))

from services.auth_tokens import generate_token, verify_token

SECRET = "test-secret-key"


def test_activation_token_roundtrip():
    token = generate_token(SECRET, 202507533, "s-bassant.meselhy@zewailcity.edu.eg", purpose="activation")
    data, err = verify_token(SECRET, token, purpose="activation")
    assert err is None
    assert data["user_id"] == 202507533
    assert data["email"] == "s-bassant.meselhy@zewailcity.edu.eg"


def test_reset_token_wrong_purpose_rejected():
    token = generate_token(SECRET, 202507533, "student@zewailcity.edu.eg", purpose="reset")
    data, err = verify_token(SECRET, token, purpose="activation")
    assert data is None
    assert err is not None


def test_tampered_token_rejected():
    token = generate_token(SECRET, 202507533, "student@zewailcity.edu.eg", purpose="reset")
    data, err = verify_token(SECRET, token + "tampered", purpose="reset")
    assert data is None
    assert err is not None