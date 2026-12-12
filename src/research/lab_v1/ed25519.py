"""Ed25519 adapter retaining the existing raw seed, public key and signature formats."""
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey


def _private(seed):
    if not isinstance(seed, (bytes, bytearray)) or len(seed) != 32:
        raise ValueError("ED25519_SEED_LENGTH")
    return Ed25519PrivateKey.from_private_bytes(bytes(seed))


def public_key(seed):
    return _private(seed).public_key().public_bytes_raw()


def sign(seed, message):
    if not isinstance(message, (bytes, bytearray)):
        raise ValueError("ED25519_MESSAGE")
    return _private(seed).sign(bytes(message))


def verify(public, message, signature):
    if not all(isinstance(item, (bytes, bytearray)) for item in (public, message, signature)):
        return False
    try:
        Ed25519PublicKey.from_public_bytes(bytes(public)).verify(bytes(signature), bytes(message))
        return True
    except (ValueError, InvalidSignature):
        return False


__all__ = ["public_key", "sign", "verify"]
