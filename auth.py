import jwt


def decode_customer_token(token: str, secret: str) -> str:
    claims = jwt.decode(token, secret, algorithms=["HS256"], options={"require": ["exp", "sub"]})
    customer_id = claims["sub"]
    if not isinstance(customer_id, str) or not customer_id.strip():
        raise jwt.InvalidTokenError("invalid subject")
    return customer_id
