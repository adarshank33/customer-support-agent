"""Demo only: prints a login token. Usage: python make_token.py cust-1"""
import os, sys, time
import jwt
from dotenv import load_dotenv

load_dotenv()
print(jwt.encode({"sub": sys.argv[1], "exp": int(time.time()) + 3600}, os.environ["JWT_SECRET"], "HS256"))
