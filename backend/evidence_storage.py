from __future__ import annotations

import base64
import os
import secrets
from dataclasses import dataclass
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

_MAGIC = b"HCE1"
_NONCE_SIZE = 12


@dataclass(frozen=True)
class EvidenceStorage:
    root: Path
    key: bytes

    @classmethod
    def from_env(cls) -> "EvidenceStorage":
        root = Path(os.getenv("EVIDENCE_STORAGE_DIR", "private_uploads")).resolve()
        raw_key = os.getenv("EVIDENCE_ENCRYPTION_KEY", "").strip()
        key_file = os.getenv("EVIDENCE_ENCRYPTION_KEY_FILE", "").strip()
        if key_file:
            raw_key = Path(key_file).read_text(encoding="utf-8").strip()
        if not raw_key:
            raise RuntimeError("Evidence encryption key is required")
        try:
            key = base64.urlsafe_b64decode(raw_key.encode("ascii"))
        except Exception as exc:
            raise RuntimeError("Invalid evidence encryption key encoding") from exc
        if len(key) != 32:
            raise RuntimeError("Evidence encryption key must decode to 32 bytes")
        root.mkdir(parents=True, exist_ok=True)
        return cls(root=root, key=key)

    def _path(self, storage_id: str) -> Path:
        if len(storage_id) != 32 or any(ch not in "0123456789abcdef" for ch in storage_id):
            raise ValueError("Invalid storage id")
        path = (self.root / f"{storage_id}.bin").resolve()
        if path.parent != self.root:
            raise ValueError("Invalid storage path")
        return path

    def put(self, content: bytes) -> str:
        storage_id = secrets.token_hex(16)
        nonce = secrets.token_bytes(_NONCE_SIZE)
        ciphertext = AESGCM(self.key).encrypt(nonce, content, _MAGIC)
        payload = _MAGIC + nonce + ciphertext
        self._path(storage_id).write_bytes(payload)
        return storage_id

    def get(self, storage_id: str) -> bytes:
        payload = self._path(storage_id).read_bytes()
        if len(payload) < len(_MAGIC) + _NONCE_SIZE + 16 or not payload.startswith(_MAGIC):
            raise ValueError("Invalid encrypted evidence format")
        nonce = payload[len(_MAGIC):len(_MAGIC) + _NONCE_SIZE]
        ciphertext = payload[len(_MAGIC) + _NONCE_SIZE:]
        return AESGCM(self.key).decrypt(nonce, ciphertext, _MAGIC)

    def delete(self, storage_id: str) -> bool:
        path = self._path(storage_id)
        if not path.exists():
            return False
        path.unlink()
        return True

    def list_storage_ids(self) -> set[str]:
        result: set[str] = set()
        for path in self.root.glob("*.bin"):
            stem = path.stem
            if len(stem) == 32 and all(ch in "0123456789abcdef" for ch in stem):
                result.add(stem)
        return result
