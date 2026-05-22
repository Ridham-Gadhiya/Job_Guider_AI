from jose import jwt
from datetime import datetime, timedelta

SECRET_KEY = "94b992330623d5d12926a0e344cb369ae8c28355fa64f1f2fc311b8fbc97e278"
ALGORITHM = "HS256"

def create_access_token(data: dict):
    to_encode = data.copy()

    expire = datetime.utcnow() + timedelta(days=1)

    to_encode.update({"exp": expire})

    encoded_jwt = jwt.encode(
        to_encode,
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    return encoded_jwt