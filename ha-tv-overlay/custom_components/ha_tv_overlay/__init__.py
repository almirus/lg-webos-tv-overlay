"""LG webOS TV overlay installer.

Uploads the overlay IPK to a rooted TV over SSH and installs it with the
webOS app install service. Exposes a `ha_tv_overlay.reinstall` service so the
app can be refreshed after an update.
"""

from __future__ import annotations

import asyncio
import logging
import os

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import config_validation as cv

from .const import (
    APP_ID,
    DOMAIN,
    IPK_NAME,
    REMOTE_APPS,
    REMOTE_TMP,
    SERVICE_REINSTALL,
)
from .ssh import install_sync

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[str] = []

REINSTALL_SCHEMA = vol.Schema(
    {
        vol.Optional("entry_id"): cv.string,
    }
)


def _ipk_path() -> str:
    return os.path.join(os.path.dirname(__file__), IPK_NAME)


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Register the reinstall service once."""
    hass.data.setdefault(DOMAIN, {})

    async def _handle_reinstall(call: ServiceCall) -> None:
        entry_id = call.data.get("entry_id")
        entries = (
            [hass.config_entries.async_get_entry(entry_id)]
            if entry_id
            else list(hass.config_entries.async_entries(DOMAIN))
        )
        for entry in [e for e in entries if e is not None]:
            data = entry.data
            try:
                installed_to = await asyncio.to_thread(
                    install_sync,
                    data["host"],
                    data["port"],
                    data["username"],
                    data["password"],
                    _ipk_path(),
                    APP_ID,
                    REMOTE_TMP,
                    REMOTE_APPS,
                )
                _LOGGER.info("Overlay reinstalled on %s", installed_to)
            except Exception:  # noqa: BLE001 - log and keep going
                _LOGGER.exception("Reinstall failed for %s", data.get("host"))

    hass.services.async_register(
        DOMAIN, SERVICE_REINSTALL, _handle_reinstall, schema=REINSTALL_SCHEMA
    )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """A config entry just means 'this TV is set up and has the app installed'."""
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = entry.data
    _LOGGER.debug(
        "Configured webOS TV %s (%s, webOS %s)",
        entry.data.get("host"),
        entry.data.get("arch"),
        entry.data.get("os_version"),
    )
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Forget the entry."""
    hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
    return True
