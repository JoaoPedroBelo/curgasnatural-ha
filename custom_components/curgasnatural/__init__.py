"""The CUR Gás Natural integration.

Author: João Belo
Independent open-source integration for the Portuguese natural-gas supplier of
last resort (Comercializador de Último Recurso) customer portal. Not affiliated
with Galp, Lisboagás or any CUR entity.
"""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType

from .const import DOMAIN
from .coordinator import CurGasNaturalCoordinator
from .services import async_setup_services

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
]

# Configured through the UI only; there is no YAML configuration.
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the service actions once for the domain.

    Done here rather than per entry so the action exists (and validates) even
    while no entry is loaded, as Home Assistant's service guidelines require.
    """
    async_setup_services(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up CUR Gás Natural from a config entry."""
    _LOGGER.debug("Setting up CUR Gás Natural integration")

    coordinator = CurGasNaturalCoordinator(hass, {**entry.data, **entry.options})

    # Fail fast (ConfigEntryNotReady triggers HA retry) if the first poll fails.
    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    # Poll twice a day instead of on a periodic interval.
    coordinator.async_setup_schedule()
    entry.async_on_unload(coordinator.async_teardown_schedule)

    # The conversion factor is read at setup, so apply an options edit by
    # reloading the entry.
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))

    # No contract number here: logs get pasted into bug reports.
    _LOGGER.info("CUR Gás Natural setup complete")
    return True


async def async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload the entry after its options change."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    _LOGGER.debug("Unloading CUR Gás Natural integration")

    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

    if unload_ok:
        coordinator: CurGasNaturalCoordinator = hass.data[DOMAIN].pop(entry.entry_id)
        await coordinator.client.close()

    return unload_ok
