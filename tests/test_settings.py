import pytest
from pydantic import ValidationError
from app.config.settings import Settings


@pytest.mark.parametrize("key", [None, ""])
def test_api_key_is_required(monkeypatch, key):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    if key is not None:
        monkeypatch.setenv("OPENAI_API_KEY", key)
    with pytest.raises(ValidationError):
        Settings(_env_file=None)
