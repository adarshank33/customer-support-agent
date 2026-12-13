"""Local demo utility. Usage: python make_token.py cust-1"""
import os
import sys
import time

import jwt
from dotenv import load_dotenv

load_dotenv()
if len(sys.argv) != 2 or not sys.argv[1].strip():
    raise SystemExit("Usage: python make_token.py CUSTOMER_ID")

secret = os.environ.get("JWT_SECRET")
if not secret or len(secret) < 32 or secret.startswith("replace_with_"):
    raise SystemExit("Set JWT_SECRET to a random value of at least 32 characters in .env")

token = jwt.encode({"sub": sys.argv[1], "exp": int(time.time()) + 3600}, secret, algorithm="HS256")
print(token)
