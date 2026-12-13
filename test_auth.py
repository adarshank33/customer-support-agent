import time

import jwt
import pytest

from auth import decode_customer_token


SECRET = "test-secret-that-is-long-enough-for-this-test"


def test_decodes_customer_subject():
    token = jwt.encode({"sub": "cust-1", "exp": int(time.time()) + 60}, SECRET, algorithm="HS256")
    assert decode_customer_token(token, SECRET) == "cust-1"


def test_rejects_expired_token():
    token = jwt.encode({"sub": "cust-1", "exp": int(time.time()) - 1}, SECRET, algorithm="HS256")
    with pytest.raises(jwt.InvalidTokenError):
        decode_customer_token(token, SECRET)


def test_requires_subject_claim():
    token = jwt.encode({"exp": int(time.time()) + 60}, SECRET, algorithm="HS256")
    with pytest.raises(jwt.InvalidTokenError):
        decode_customer_token(token, SECRET)
