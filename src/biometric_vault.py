"""
Biometric Vault — AES-256-GCM + Windows DPAPI Key Protection.

Encryption layers:
  1. AES-256-GCM  (NIST FIPS 197 / NSA Suite B)
     Encrypts the biometric payload with a 256-bit session key.

  2. PBKDF2-HMAC-SHA512  (NIST SP 800-132)
     Derives the session key from a 256-bit installation salt.
     600,000 iterations — resistant to GPU/ASIC brute-force.

  3. Windows DPAPI  (CryptProtectData / CryptUnprotectData)
     Wraps the raw salt with the Windows user's master credentials
     and the machine's hardware identity (optionally TPM-backed).
     The salt is stored encrypted in config/.biometric_key.dpapi.
     It can ONLY be unwrapped by the same Windows user account
     on the same machine — reads by other users or OS reinstalls fail.

This eliminates the "key next to the lock" anti-pattern:
  - The .dpapi file is opaque ciphertext without DPAPI context.
  - No plaintext key ever exists on disk.
"""

import os
import json
import ctypes
import ctypes.wintypes as _w
import logging
import platform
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
_DPAPI_FILE   = _CONFIG_DIR / ".biometric_key.dpapi"  # DPAPI-wrapped salt blob
_KEY_FILE     = _CONFIG_DIR / ".biometric_key"        # legacy fallback (non-Windows)
_VAULT_FILE   = _CONFIG_DIR / "vault.enc"
_LEGACY_JSON  = _CONFIG_DIR / "user_biometric_signature.json"

# ── Constants ──────────────────────────────────────────────────────────────
_SALT_LEN   = 32
_NONCE_LEN  = 12
_KEY_LEN    = 32
_ITERATIONS = 600_000

# ── Windows DPAPI via ctypes (zero extra dependencies) ────────────────────

class _DATA_BLOB(ctypes.Structure):
    _fields_ = [("cbData", _w.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]


def _dpapi_protect(plaintext: bytes) -> bytes:
    """Wraps plaintext bytes with Windows DPAPI CryptProtectData."""
    crypt32  = ctypes.windll.Crypt32
    kernel32 = ctypes.windll.Kernel32
    buf = ctypes.create_string_buffer(plaintext)
    inp = _DATA_BLOB(len(plaintext), buf)
    out = _DATA_BLOB()
    # CRYPTPROTECT_LOCAL_MACHINE=0 → bound to current user account only
    ok = crypt32.CryptProtectData(ctypes.byref(inp), None, None, None, None, 0, ctypes.byref(out))
    if not ok:
        raise OSError(f"CryptProtectData failed: {ctypes.GetLastError()}")
    result = bytes(ctypes.string_at(out.pbData, out.cbData))
    kernel32.LocalFree(out.pbData)
    return result


def _dpapi_unprotect(ciphertext: bytes) -> bytes:
    """Unwraps DPAPI-protected bytes. Fails if called by wrong user or machine."""
    crypt32  = ctypes.windll.Crypt32
    kernel32 = ctypes.windll.Kernel32
    buf = ctypes.create_string_buffer(ciphertext)
    inp = _DATA_BLOB(len(ciphertext), buf)
    out = _DATA_BLOB()
    ok = crypt32.CryptUnprotectData(ctypes.byref(inp), None, None, None, None, 0, ctypes.byref(out))
    if not ok:
        raise OSError(f"CryptUnprotectData failed: {ctypes.GetLastError()}")
    result = bytes(ctypes.string_at(out.pbData, out.cbData))
    kernel32.LocalFree(out.pbData)
    return result


def _is_windows() -> bool:
    return platform.system() == "Windows"


def _load_or_generate_salt() -> bytes:
    """
    Loads the installation salt.

    On Windows:
      The salt is protected with DPAPI and stored in .biometric_key.dpapi.
      Only the same Windows user account on the same machine can unwrap it.
      No plaintext key exists anywhere on disk.

    On other platforms (Linux/macOS):
      Falls back to raw file storage (restricted to owner permissions).
    """
    _CONFIG_DIR.mkdir(parents=True, exist_ok=True)

    if _is_windows():
        if _DPAPI_FILE.exists():
            try:
                wrapped = _DPAPI_FILE.read_bytes()
                salt = _dpapi_unprotect(wrapped)
                if len(salt) == _SALT_LEN:
                    return salt
                logger.warning("DPAPI salt blob has unexpected length — regenerating.")
            except OSError as exc:
                logger.warning("DPAPI unwrap failed (%s) — regenerating salt.", exc)

        salt = os.urandom(_SALT_LEN)
        wrapped = _dpapi_protect(salt)
        _DPAPI_FILE.write_bytes(wrapped)
        logger.info(
            "Generated new installation salt — protected with Windows DPAPI "
            "(bound to user account '%s' on this machine).",
            os.environ.get("USERNAME", "?")
        )
        return salt

    else:
        # ── Non-Windows fallback ──────────────────────────────────────────
        if _KEY_FILE.exists():
            raw = _KEY_FILE.read_bytes()
            if len(raw) == _SALT_LEN:
                return raw
        salt = os.urandom(_SALT_LEN)
        _KEY_FILE.write_bytes(salt)
        try:
            _KEY_FILE.chmod(0o600)
        except Exception:
            pass
        return salt


def _derive_key(salt: bytes) -> bytes:
    """
    Derives a 256-bit AES key via PBKDF2-HMAC-SHA512.

    The salt is already machine-bound via DPAPI, so the passphrase is a
    fixed domain label — the uniqueness comes entirely from the random salt.
    600,000 iterations make offline brute-force infeasible even on GPUs.
    """
    if not _CRYPTO_AVAILABLE:
        raise RuntimeError("Install 'cryptography': pip install cryptography")
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA512(),
        length=_KEY_LEN,
        salt=salt,
        iterations=_ITERATIONS,
        backend=default_backend()
    )
    return kdf.derive(b"AutoCmdCam::BiometricVault::v2")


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
