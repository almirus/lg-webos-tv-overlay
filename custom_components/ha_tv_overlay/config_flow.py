"""Config flow: asks for the TV address, checks SSH, installs the overlay app."""

from __future__ import annotations

import asyncio
import logging
import os

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResult

from .const import (
    APP_ID,
    DEFAULT_PORT,
    DEFAULT_USERNAME,
    DOMAIN,
    IPK_NAME,
    REMOTE_APPS,
    REMOTE_TMP,
)
from .ssh import (
    AuthError,
    InstallError,
    NoLunaError,
    NotRootError,
    install_sync,
    probe_sync,
)

_LOGGER = logging.getLogger(__name__)

STEP_USER = vol.Schema(
    {
        vol.Required("host"): str,
        vol.Optional("port", default=DEFAULT_PORT): int,
        vol.Optional("username", default=DEFAULT_USERNAME): str,
        vol.Required("password"): str,
    }
)


def _ipk_path() -> str:
    return os.path.join(os.path.dirname(__file__), IPK_NAME)


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle the setup of one TV."""

    VERSION = 1

    async def async_step_user(self, user_input: dict | None = None) -> FlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            host = user_input["host"].strip()
            port = int(user_input.get("port", DEFAULT_PORT))
            username = user_input.get("username", DEFAULT_USERNAME).strip() or DEFAULT_USERNAME
            password = user_input["password"]

            info: dict = {}
            try:
                info = await asyncio.to_thread(probe_sync, host, port, username, password)
            except AuthError:
                errors["base"] = "invalid_auth"
            except NotRootError:
                errors["base"] = "not_root"
            except NoLunaError:
                errors["base"] = "no_luna"
            except Exception:  # noqa: BLE001 - SshError and anything else
                _LOGGER.exception("SSH probe failed for %s:%s", host, port)
                errors["base"] = "cannot_connect"

            if not errors:
                await self.async_set_unique_id(f"{host}:{port}")
                self._abort_if_unique_id_configured()

                try:
                    await asyncio.to_thread(
                        install_sync,
                        host,
                        port,
                        username,
                        password,
                        _ipk_path(),
                        APP_ID,
                        REMOTE_TMP,
                        REMOTE_APPS,
                    )
                except InstallError as err:
                    _LOGGER.error("overlay install failed: %s", err)
                    errors["base"] = "install_failed"
                except AuthError:
                    errors["base"] = "invalid_auth"
                except Exception:  # noqa: BLE001
                    _LOGGER.exception("unexpected error while installing on %s", host)
                    errors["base"] = "unknown"

            if not errors:
                return self.async_create_entry(
                    title=f"webOS TV {host}",
                    data={
                        "host": host,
                        "port": port,
                        "username": username,
                        "password": password,
                        "arch": info.get("arch", "unknown"),
                        "os_version": info.get("os_version", "unknown"),
                    },
                )

        return self.async_show_form(
            step_id="user",
            data_schema=STEP_USER,
            errors=errors,
        )
