
import pytest
from pydantic import ValidationError

from app.config import Settings


def test_valid_security_configuration_is_accepted():
    config = Settings(
        JWT_SECRET_KEY="a" * 40,
        JWT_ALGORITHM="HS256",
        ACCESS_TOKEN_EXPIRE_MINUTES=60,
    )

    assert config.JWT_ALGORITHM == "HS256"
    assert config.ACCESS_TOKEN_EXPIRE_MINUTES == 60


def test_jwt_secret_shorter_than_32_characters_is_rejected():
    with pytest.raises(ValidationError):
        Settings(
            JWT_SECRET_KEY="a" * 31,
            JWT_ALGORITHM="HS256",
            ACCESS_TOKEN_EXPIRE_MINUTES=60,
        )


def test_unsupported_jwt_algorithm_is_rejected():
    with pytest.raises(ValidationError):
        Settings(
            JWT_SECRET_KEY="a" * 40,
            JWT_ALGORITHM="HS512",
            ACCESS_TOKEN_EXPIRE_MINUTES=60,
        )


@pytest.mark.parametrize("expiry", [4, 1441])
def test_invalid_token_expiry_is_rejected(expiry):
    with pytest.raises(ValidationError):
        Settings(
            JWT_SECRET_KEY="a" * 40,
            JWT_ALGORITHM="HS256",
            ACCESS_TOKEN_EXPIRE_MINUTES=expiry,
        )
