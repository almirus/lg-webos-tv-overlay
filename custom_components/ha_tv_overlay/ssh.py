"""SSH helpers for the LG webOS TV overlay installer.

Everything here is blocking (paramiko); callers run it in an executor.
"""

from __future__ import annotations

import logging
import os

_LOGGER = logging.getLogger(__name__)


class SshError(Exception):
    """Base error for all SSH operations."""


class AuthError(SshError):
    """Credentials rejected by the TV."""


class NotRootError(SshError):
    """Connected, but the session is not root."""


class NoLunaError(SshError):
    """Connected as root, but this does not look like a webOS TV."""


class InstallError(SshError):
    """The IPK could not be installed or did not appear afterwards."""


def _connect(host: str, port: int, username: str, password: str, timeout: int = 12):
    """Open an SSH connection to the TV."""
    import paramiko

    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        client.connect(
            host,
            port=port,
            username=username,
            password=password,
            timeout=timeout,
            banner_timeout=timeout,
            auth_timeout=timeout,
            allow_agent=False,
            look_for_keys=False,
        )
    except paramiko.AuthenticationException as err:
        raise AuthError("authentication failed") from err
    except Exception as err:  # noqa: BLE001 - surfaced to the config flow
        raise SshError(str(err)) from err
    return client


def _run(client, command: str, timeout: int = 25) -> tuple[int, str, str]:
    """Run a command and return (exit code, stdout, stderr)."""
    _stdin, stdout, stderr = client.exec_command(command, timeout=timeout)
    out = stdout.read().decode("utf-8", "replace")
    err = stderr.read().decode("utf-8", "replace")
    code = stdout.channel.recv_exit_status()
    return code, out, err


def probe_sync(host: str, port: int, username: str, password: str) -> dict:
    """Verify SSH, root access and that the TV answers on the luna bus."""
    client = _connect(host, port, username, password)
    try:
        _code, out, _err = _run(client, "id -u")
        if out.strip() != "0":
            raise NotRootError(f"uid={out.strip()!r}")

        _code, out, _err = _run(client, "command -v luna-send || true")
        if "luna-send" not in out:
            raise NoLunaError("luna-send not found")

        _code, out, _err = _run(
            client,
            "uname -m; sed -n 's/^VERSION=\"\\(.*\\)\"/\\1/p' /etc/os-release 2>/dev/null",
        )
        lines = [ln.strip() for ln in out.splitlines() if ln.strip()]
        return {
            "arch": lines[0] if lines else "unknown",
            "os_version": lines[1] if len(lines) > 1 else "unknown",
        }
    finally:
        client.close()


def install_sync(
    host: str,
    port: int,
    username: str,
    password: str,
    ipk_path: str,
    app_id: str,
    remote_tmp: str,
    remote_apps: str,
) -> str:
    """Upload the IPK over SFTP and install it through the app install service."""
    if not os.path.isfile(ipk_path):
        raise InstallError(f"ipk not found: {ipk_path}")

    client = _connect(host, port, username, password)
    try:
        remote_ipk = f"{remote_tmp}/{app_id}.ipk"

        # make sure the staging directory exists (it does on any rooted TV, but be safe)
        _run(client, f"mkdir -p {remote_tmp}")

        sftp = client.open_sftp()
        try:
            sftp.put(ipk_path, remote_ipk)
            size = sftp.stat(remote_ipk).st_size
        finally:
            sftp.close()

        if size != os.path.getsize(ipk_path):
            raise InstallError("upload size mismatch")

        payload = (
            '{"id":"%s","ipkUrl":"%s","subscribe":true}' % (app_id, remote_ipk)
        )
        command = (
            "luna-send -n 1 -w 20000 -f -a com.webos.appInstallService "
            "luna://com.webos.appInstallService/dev/install '%s'" % payload
        )
        _code, out, err = _run(client, command, timeout=30)
        _LOGGER.debug("install output: %s %s", out, err)

        check = (
            "test -f {apps}/{app}/index.html && echo INSTALLED || echo MISSING"
        ).format(apps=remote_apps, app=app_id)
        _code, out, _err = _run(client, check)
        if "INSTALLED" not in out:
            raise InstallError(f"app not found after install; last output: {out.strip()!r}")

        _run(client, f"rm -f {remote_ipk}")
        return f"{remote_apps}/{app_id}"
    finally:
        client.close()
