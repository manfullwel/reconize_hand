"""
Biometric Vault — AES-256-GCM Military-Grade Encryption Module.

Encrypts and decrypts the user's personal anthropometric biometric signature
using AES-256-GCM with PBKDF2-HMAC-SHA512 key derivation (NIST SP 800-132).

Key derivation parameters:
  - Algorithm : PBKDF2-HMAC-SHA512
  - Iterations: 600,000  (NIST recommended minimum for 2024+)
  - Salt      : 32 bytes, randomly generated per installation
  - Key length: 32 bytes (256 bits)

Cipher parameters:
  - Mode      : AES-256-GCM (authenticated encryption with integrity check)
  - Nonce     : 12 bytes, randomly generated per encryption call
  - Tag length: 16 bytes (128-bit authentication tag)

The vault key is derived from an installation-specific salt stored in
config/.biometric_key  — this file must NEVER be committed to git.
"""

import os
import json
import struct
import logging
from typing import Dict, Any, Optional
from pathlib import Path

try:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.backends import default_backend
    _CRYPTO_AVAILABLE = True
except ImportError:
    _CRYPTO_AVAILABLE = False

logger = logging.getLogger("AutoCmdCam.BiometricVault")

# ── Paths ──────────────────────────────────────────────────────────────────
_CONFIG_DIR   = Path("config")
_KEY_FILE     = _CONFIG_DIR / ".biometric_key"     # local-only, git-ignored
_VAULT_FILE   = _CONFIG_DIR / "vault.enc"          # encrypted blob
_LEGACY_JSON  = _CONFIG_DIR / "user_biometric_signature.json"

# ── Constants ──────────────────────────────────────────────────────────────
_SALT_LEN   = 32      # bytes
_NONCE_LEN  = 12      # bytes  (GCM standard)
_KEY_LEN    = 32      # bytes  (AES-256)
_ITERATIONS = 600_000 # PBKDF2 iterations


def _derive_key(salt: bytes) -> bytes:
    """Derives a 256-bit AES key from the installation salt via PBKDF2-HMAC-SHA512."""
    if not _CRYPTO_AVAILABLE:
        raise RuntimeError("Install 'cryptography': pip install cryptography")

    # The passphrase is bound to the machine's username + a fixed domain label.
    # It is NOT a user-chosen password — it is deterministic per machine account.
    domain   = b"AutoCmdCam::BiometricVault::v1"
    machine  = os.environ.get("USERNAME", "default").encode()
    passphrase = domain + b"::" + machine

    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA512(),
        length=_KEY_LEN,
        salt=salt,
        iterations=_ITERATIONS,
        backend=default_backend()
    )
    return kdf.derive(passphrase)


def _load_or_generate_salt() -> bytes:
    """Loads the installation salt from disk, or generates and saves a new one."""
    _CONFIG_DIR.mkdir(parents=True, exist_ok=True)

    if _KEY_FILE.exists():
        raw = _KEY_FILE.read_bytes()
        if len(raw) == _SALT_LEN:
            return raw
        logger.warning("Salt file appears corrupt — regenerating.")

    salt = os.urandom(_SALT_LEN)
    _KEY_FILE.write_bytes(salt)

    # Restrict permissions on Unix-like systems (no-op on Windows, handled by NTFS)
    try:
        _KEY_FILE.chmod(0o600)
    except Exception:
        pass

    logger.info("Generated new installation-unique biometric vault salt.")
    return salt


def encrypt_biometric(payload: Dict[str, Any]) -> bool:
    """
    Encrypts a biometric signature dict and writes the ciphertext to vault.enc.

    Wire format (all big-endian):
        [salt (32 B)] [nonce (12 B)] [ciphertext+tag (variable)]

    Returns True on success.
    """
    if not _CRYPTO_AVAILABLE:
        logger.error("cryptography package not available — cannot encrypt.")
        return False

    try:
        salt  = _load_or_generate_salt()
        key   = _derive_key(salt)
        nonce = os.urandom(_NONCE_LEN)
        aes   = AESGCM(key)

        plaintext  = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        ciphertext = aes.encrypt(nonce, plaintext, None)

        blob = salt + nonce + ciphertext
        _VAULT_FILE.write_bytes(blob)
        logger.info("Biometric signature encrypted to vault.enc (%d bytes).", len(blob))
        return True

    except Exception as exc:
        logger.error("Encryption failed: %s", exc)
        return False


def decrypt_biometric() -> Optional[Dict[str, Any]]:
    """
    Decrypts vault.enc using the local installation key.

    Returns the biometric dict, or None if the vault is absent, corrupt,
    or the key does not match (tamper-evident via GCM authentication tag).
    """
    if not _CRYPTO_AVAILABLE:
        logger.error("cryptography package not available — cannot decrypt.")
        return None

    if not _VAULT_FILE.exists():
        # Graceful fallback: read legacy plaintext JSON (first-run migration)
        if _LEGACY_JSON.exists():
            logger.warning(
                "vault.enc not found — reading legacy plaintext JSON. "
                "Run --scan-hand to migrate to encrypted vault."
            )
            with open(_LEGACY_JSON, "r", encoding="utf-8") as fh:
                return json.load(fh)
        return None

    try:
        blob = _VAULT_FILE.read_bytes()

        if len(blob) < _SALT_LEN + _NONCE_LEN + 1:
            logger.error("vault.enc is too short — file may be corrupt.")
            return None

        salt      = blob[:_SALT_LEN]
        nonce     = blob[_SALT_LEN:_SALT_LEN + _NONCE_LEN]
        ciphertext = blob[_SALT_LEN + _NONCE_LEN:]

        key  = _derive_key(salt)
        aes  = AESGCM(key)
        plain = aes.decrypt(nonce, ciphertext, None)

        return json.loads(plain.decode("utf-8"))

    except Exception as exc:
        # GCM tag mismatch raises InvalidTag — covers tampering and wrong key
        logger.error("Vault decryption failed (wrong key or tampered data): %s", exc)
        return None


def migrate_legacy_to_vault() -> bool:
    """
    One-shot migration: reads the legacy plaintext JSON, encrypts it,
    writes vault.enc, then removes the plaintext file.

    Safe to call multiple times — exits early if no migration is needed.
    """
    if not _LEGACY_JSON.exists():
        return False

    try:
        with open(_LEGACY_JSON, "r", encoding="utf-8") as fh:
            payload = json.load(fh)

        ok = encrypt_biometric(payload)
        if ok:
            _LEGACY_JSON.unlink()
            logger.info("Legacy plaintext biometric JSON migrated and removed.")
        return ok

    except Exception as exc:
        logger.error("Migration failed: %s", exc)
        return False
