"""A small, dependency-free Ed25519 implementation (RFC 8032).

The repository declares no cryptography package. This module implements only
the signature operations the run anchor needs: derive a public key from a
32-byte seed, sign a message, and verify a signature. It is not a general
purpose cryptographic library and it makes no side-channel claim.

The arithmetic follows the reference description: extended Edwards
coordinates, the standard base point, SHA-512, and the group order L. The
implementation refuses malformed points, a scalar outside the group, and a
signature with a non-canonical length.
"""
from __future__ import annotations

import hashlib

P = 2 ** 255 - 19
L = 2 ** 252 + 27742317777372353535851937790883648493
D = -121665 * pow(121666, P - 2, P) % P
I = pow(2, (P - 1) // 4, P)


def _inv(value):
    return pow(value, P - 2, P)


def _x_recover(y):
    xx = (y * y - 1) * _inv(D * y * y + 1)
    x = pow(xx, (P + 3) // 8, P)
    if (x * x - xx) % P != 0:
        x = (x * I) % P
    if x % 2 != 0:
        x = P - x
    return x


_BY = 4 * _inv(5) % P
_BX = _x_recover(_BY)
_BASE = (_BX % P, _BY % P, 1, (_BX * _BY) % P)
_IDENTITY = (0, 1, 1, 0)


def _add(left, right):
    x1, y1, z1, t1 = left
    x2, y2, z2, t2 = right
    a = (y1 - x1) * (y2 - x2) % P
    b = (y1 + x1) * (y2 + x2) % P
    c = 2 * D * t1 * t2 % P
    d = 2 * z1 * z2 % P
    e = b - a
    f = d - c
    g = d + c
    h = b + a
    return (e * f % P, g * h % P, f * g % P, e * h % P)


def _multiply(point, scalar):
    result = _IDENTITY
    addend = point
    while scalar:
        if scalar & 1:
            result = _add(result, addend)
        addend = _add(addend, addend)
        scalar >>= 1
    return result


def _encode(point):
    x, y, z, _ = point
    zi = _inv(z)
    x, y = x * zi % P, y * zi % P
    raw = bytearray(y.to_bytes(32, "little"))
    raw[31] |= (x & 1) << 7
    return bytes(raw)


def _decode(raw):
    if not isinstance(raw, (bytes, bytearray)) or len(raw) != 32:
        raise ValueError("ED25519_POINT_LENGTH")
    value = int.from_bytes(raw, "little")
    sign = value >> 255
    y = value & ((1 << 255) - 1)
    if y >= P:
        raise ValueError("ED25519_POINT_RANGE")
    x = _x_recover(y)
    if (x & 1) != sign:
        x = P - x
    point = (x, y, 1, x * y % P)
    if _encode(point) != bytes(raw):
        raise ValueError("ED25519_POINT_ENCODING")
    return point


def public_key(seed):
    """Derive the 32-byte public key from a 32-byte seed."""
    if not isinstance(seed, (bytes, bytearray)) or len(seed) != 32:
        raise ValueError("ED25519_SEED_LENGTH")
    digest = hashlib.sha512(bytes(seed)).digest()
    scalar = int.from_bytes(digest[:32], "little")
    scalar &= (1 << 254) - 8
    scalar |= 1 << 254
    return _encode(_multiply(_BASE, scalar))


def sign(seed, message):
    """Return the 64-byte deterministic signature of ``message``."""
    if not isinstance(seed, (bytes, bytearray)) or len(seed) != 32:
        raise ValueError("ED25519_SEED_LENGTH")
    if not isinstance(message, (bytes, bytearray)):
        raise ValueError("ED25519_MESSAGE")
    digest = hashlib.sha512(bytes(seed)).digest()
    scalar = int.from_bytes(digest[:32], "little")
    scalar &= (1 << 254) - 8
    scalar |= 1 << 254
    prefix = digest[32:]
    public = _encode(_multiply(_BASE, scalar))
    nonce = int.from_bytes(hashlib.sha512(prefix + bytes(message)).digest(), "little") % L
    encoded_r = _encode(_multiply(_BASE, nonce))
    challenge = int.from_bytes(
        hashlib.sha512(encoded_r + public + bytes(message)).digest(), "little") % L
    response = (nonce + challenge * scalar) % L
    return encoded_r + response.to_bytes(32, "little")


def verify(public, message, signature):
    """Return True only for a valid signature by ``public`` over ``message``."""
    try:
        if not isinstance(public, (bytes, bytearray)) or len(public) != 32:
            return False
        if not isinstance(signature, (bytes, bytearray)) or len(signature) != 64:
            return False
        if not isinstance(message, (bytes, bytearray)):
            return False
        point = _decode(public)
        r = _decode(signature[:32])
        s = int.from_bytes(signature[32:], "little")
        if s >= L:
            return False
        challenge = int.from_bytes(
            hashlib.sha512(bytes(signature[:32]) + bytes(public) + bytes(message)).digest(),
            "little") % L
        return _encode(_multiply(_BASE, s)) == _encode(_add(r, _multiply(point, challenge)))
    except ValueError:
        return False


__all__ = ["public_key", "sign", "verify"]
