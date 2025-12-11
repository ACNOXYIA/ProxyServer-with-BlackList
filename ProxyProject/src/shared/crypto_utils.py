import os
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.ec import (
    EllipticCurvePublicKey,
    EllipticCurvePrivateKey,
)

def load_private_key(private_key_file: str):
    """
    Loads a pem key from local disk
    Unencrypted for the sake of simplicity
    """
    with open(private_key_file, "rb") as f:
        return serialization.load_pem_private_key(
            f.read(), password=None
        )


def load_public_key(public_key_file: str):
    # Loads a public pem key from and return object

    with open(public_key_file, "rb") as f:
        return serialization.load_pem_public_key(f.read())


def get_session_key(own_private_key: EllipticCurvePrivateKey, other_public_key: EllipticCurvePublicKey) -> bytes:
    """
    Performs an ECDH key exchange and a 32 byte key
    Using SHA256 HKDF
    """
    shared_secret = own_private_key.exchange(
        ec.ECDH(), other_public_key
    )

    hkdf = HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=None,
        info=b"admin-control-protocol"
    )
    return hkdf.derive(shared_secret)
def encrypt_message(session_key: bytes, message: bytes) -> bytes:
    """
    AES-GCM encryption returns 12-byte nonce + encrypted data
    """
    aead = AESGCM(session_key)
    nonce = os.urandom(12)
    encrypt_data = aead.encrypt(nonce, message, None)
    return nonce + encrypt_data
def decrypt_message(session_key: bytes, encrypted_block: bytes) -> bytes:
    """
    Decrypts to plaintext with AES-GCM
    """
    aead = AESGCM(session_key)
    nonce = encrypted_block[:12]
    encrypted_data = encrypted_block[12:]

    return aead.decrypt(nonce, encrypted_data, None)



