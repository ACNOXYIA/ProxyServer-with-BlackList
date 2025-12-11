import config 
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
from cryptography.hazmat.backends import default_backend
from cryptography.exceptions import InvalidKey

def create_auth_message(password: str) -> bytes:
    #Returns the binary of inputted password
    return f"AUTH {password}".encode()

def verify_password(password_message: str, stored_password_hash: str, stored_admin_salt: str) -> bool:
    try:
        section = password_message.split(b' ', 1)
        if len(section) != 2 or section[0] != b'AUTH':
            return False
        
        plain_password = section[1]

        bytes_hash = bytes.fromhex(stored_password_hash)
        bytes_salt = bytes.fromhex(stored_admin_salt)

        kdf = Scrypt(
            salt= bytes_salt,
            length=32,
            n=config.SCRYPT_N,
            r=config.SCRYPT_R,
            p=config.SCRYPT_P,
            backend=default_backend
        )
        kdf.verify(plain_password, bytes_hash)
        return True
    except InvalidKey:
        return False
    except Exception as e:
        # Catch other errors (e.g., malformed hex)
        print(f"Auth verification error: {e}")
        return False