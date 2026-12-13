"""The anonymous ID of this device, which licenses are issued for.

It must match what ``equicast-entitlements`` computes when it checks a license, so change both
together. It is computed here so a license can be requested before any add-on is installed.
"""

from __future__ import annotations


def _machine_id() -> str | None:
    import sys

    try:
        if sys.platform.startswith("linux"):
            from pathlib import Path

            for name in ("/etc/machine-id", "/var/lib/dbus/machine-id"):
                try:
                    text = Path(name).read_text(encoding="utf-8").strip()
                except OSError:
                    continue
                if text:
                    return text
        elif sys.platform == "darwin":
            import subprocess

            out = subprocess.run(
                ["/usr/sbin/ioreg", "-rd1", "-c", "IOPlatformExpertDevice"],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            ).stdout
            for line in out.splitlines():
                if "IOPlatformUUID" in line:
                    return line.split('"')[-2]
        elif sys.platform == "win32":
            import winreg

            with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"SOFTWARE\Microsoft\Cryptography",
                0,
                winreg.KEY_READ | winreg.KEY_WOW64_64KEY,
            ) as key:
                return str(winreg.QueryValueEx(key, "MachineGuid")[0])
    except OSError, IndexError, ImportError:
        return None
    return None


def _fallback_id(slug: str) -> str:
    """A random ID kept in the user's home, for systems without a machine ID."""
    import uuid
    from pathlib import Path

    path = Path.home() / f".{slug}" / "device-id"
    try:
        text = path.read_text(encoding="utf-8").strip()
        if text:
            return text
    except OSError:
        pass
    value = uuid.uuid4().hex
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value, encoding="utf-8")
    except OSError:
        pass  # not persisted: this run still has an ID
    return value


def _device_hash() -> str:
    """SHA-256 (hex) of the salted machine ID."""
    import hashlib

    from equicast._config import _catalog as catalog

    slug = catalog._section("device", "licensing.core.toml")["slug"]
    ident = _machine_id() or _fallback_id(slug)
    return hashlib.sha256(f"{slug}-device-v1:{ident}".encode()).hexdigest()
