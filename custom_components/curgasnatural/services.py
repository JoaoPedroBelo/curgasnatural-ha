"""Service actions for the CUR Gás Natural integration.

``curgasnatural.submit_reading`` communicates a meter reading — the integration's
only write. It is registered once for the domain (not per entry) and resolves
the target entry from ``config_entry_id``, which may be omitted when exactly one
contract is loaded.
"""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
import voluptuous as vol

from .const import DOMAIN
from .coordinator import CurGasNaturalCoordinator

SERVICE_SUBMIT_READING = "submit_reading"

ATTR_CONFIG_ENTRY_ID = "config_entry_id"
ATTR_VALUE = "value"


def _whole_index(value: Any) -> int:
    """Validate a meter index: a whole number of m³, zero or more.

    The number selector hands over a float (``325.0``) and a template hands over
    a string (``"325"``), so both spellings are accepted — but a fraction is
    refused rather than truncated, since a silently rounded reading is a wrong
    reading.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise vol.Invalid("expected a whole number")
    try:
        number = float(value)
    except ValueError as err:
        raise vol.Invalid("expected a whole number") from err
    if not number.is_integer():
        raise vol.Invalid("expected a whole number, without decimals")
    if number < 0:
        raise vol.Invalid("the meter index cannot be negative")
    return int(number)


SUBMIT_READING_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_CONFIG_ENTRY_ID): cv.string,
        vol.Required(ATTR_VALUE): _whole_index,
    }
)


def async_setup_services(hass: HomeAssistant) -> None:
    """Register the domain's service actions."""

    async def _submit_reading(call: ServiceCall) -> None:
        coordinator = _coordinator_for(hass, call.data.get(ATTR_CONFIG_ENTRY_ID))
        await coordinator.async_submit_reading(call.data[ATTR_VALUE])

    hass.services.async_register(
        DOMAIN,
        SERVICE_SUBMIT_READING,
        _submit_reading,
        schema=SUBMIT_READING_SCHEMA,
    )


def _coordinator_for(
    hass: HomeAssistant, entry_id: str | None
) -> CurGasNaturalCoordinator:
    """Return the coordinator of the targeted (or only) loaded entry."""
    coordinators: dict[str, CurGasNaturalCoordinator] = hass.data.get(DOMAIN, {})
    if entry_id:
        coordinator = coordinators.get(entry_id)
        if coordinator is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="entry_not_loaded",
                translation_placeholders={"entry_id": entry_id},
            )
        return coordinator
    if len(coordinators) == 1:
        return next(iter(coordinators.values()))
    raise ServiceValidationError(
        translation_domain=DOMAIN,
        translation_key="entry_required" if coordinators else "no_entry_loaded",
    )
