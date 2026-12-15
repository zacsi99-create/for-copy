"""Windows DPAPI protected NAV credential storage.

One encrypted JSON file per taxpayer under the user's local app-data folder.
No automatic migration or deletion of existing plaintext database credentials.
Windows only; decryptable by the same Windows user on the same machine.
"""
import base64
import ctypes
import json
import os
import tempfile
from ctypes import wintypes
from pathlib import Path


class NAVSecureStoreError(RuntimeError):
    pass


SECRET_FIELDS = ("password", "signature_key", "exchange_key")


class DATA_BLOB(ctypes.Structure):
    _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_byte))]


def _blob(data):
    buffer = ctypes.create_string_buffer(data)
    blob = DATA_BLOB(len(data), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_byte)))
    return blob, buffer


def _dpapi(data, encrypt):
    if os.name != "nt":
        raise NAVSecureStoreError("A DPAPI csak Windows alatt használható.")
    crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    function = crypt32.CryptProtectData if encrypt else crypt32.CryptUnprotectData
    function.restype = wintypes.BOOL
    if encrypt:
        function.argtypes = [ctypes.POINTER(DATA_BLOB), wintypes.LPCWSTR,
                             ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                             wintypes.DWORD, ctypes.POINTER(DATA_BLOB)]
    else:
        function.argtypes = [ctypes.POINTER(DATA_BLOB), ctypes.c_void_p,
                             ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                             wintypes.DWORD, ctypes.POINTER(DATA_BLOB)]
    kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    kernel32.LocalFree.restype = ctypes.c_void_p
    source, buffer = _blob(data)
    destination = DATA_BLOB()
    flags = 0x01  # CRYPTPROTECT_UI_FORBIDDEN
    if encrypt:
        ok = function(ctypes.byref(source), "AtalanyadoPro NAV", None,
                      None, None, flags, ctypes.byref(destination))
    else:
        ok = function(ctypes.byref(source), None, None,
                      None, None, flags, ctypes.byref(destination))
    if not ok:
        raise NAVSecureStoreError(
            "Windows DPAPI művelet sikertelen (hibakód: %d)." % ctypes.get_last_error()
        )
    try:
        return ctypes.string_at(destination.pbData, destination.cbData)
    finally:
        kernel32.LocalFree(ctypes.cast(destination.pbData, ctypes.c_void_p))


class NAVSecureStore:
    def __init__(self, directory=None):
        if os.name != "nt":
            raise NAVSecureStoreError("NAV titoktár: Windows szükséges.")
        if directory is None:
            local = os.environ.get("LOCALAPPDATA")
            if not local:
                raise NAVSecureStoreError("A LOCALAPPDATA nem érhető el.")
            directory = Path(local) / "AtalanyadoProDesktop" / "nav_credentials"
        self.directory = Path(directory)

    def _path(self, taxpayer_id):
        taxpayer_id = int(taxpayer_id)
        if taxpayer_id <= 0:
            raise ValueError("Érvénytelen vállalkozóazonosító.")
        return self.directory / f"taxpayer_{taxpayer_id}.dpapi.json"

    def save(self, taxpayer_id, credentials):
        """Save only secrets; non-secret NAV settings remain in existing database."""
        if not isinstance(credentials, dict):
            raise TypeError("A credentials paraméter szótár legyen.")
        secrets = {key: str(credentials.get(key) or "") for key in SECRET_FIELDS}
        if not all(secrets.values()):
            raise ValueError("Mindhárom NAV titkos adat megadása szükséges.")
        payload = json.dumps(secrets, ensure_ascii=False).encode("utf-8")
        ciphertext = _dpapi(payload, encrypt=True)
        document = json.dumps({
            "version": 1, "protection": "Windows-DPAPI-CurrentUser",
            "payload": base64.b64encode(ciphertext).decode("ascii")
        }).encode("utf-8")
        self.directory.mkdir(parents=True, exist_ok=True)
        destination = self._path(taxpayer_id)
        # Write atomically; the file must not contain plaintext credentials.
        fd, tmp = tempfile.mkstemp(prefix="nav_", suffix=".tmp", dir=self.directory)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(document)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(tmp, destination)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)
        return destination

    def load(self, taxpayer_id):
        path = self._path(taxpayer_id)
        if not path.is_file():
            return None
        try:
            document = json.loads(path.read_text(encoding="utf-8"))
            if document.get("version") != 1 or document.get("protection") != "Windows-DPAPI-CurrentUser":
                raise NAVSecureStoreError("Nem támogatott titoktár-formátum.")
            ciphertext = base64.b64decode(document["payload"], validate=True)
            secrets = json.loads(_dpapi(ciphertext, encrypt=False).decode("utf-8"))
            if not isinstance(secrets, dict) or not all(key in secrets for key in SECRET_FIELDS):
                raise NAVSecureStoreError("Hiányos NAV titoktár.")
            return {key: str(secrets[key]) for key in SECRET_FIELDS}
        except NAVSecureStoreError:
            raise
        except (OSError, ValueError, KeyError, UnicodeError) as exc:
            raise NAVSecureStoreError("A NAV titoktár nem olvasható vagy sérült.") from exc

    def exists(self, taxpayer_id):
        return self._path(taxpayer_id).is_file()
