"""The Brother Embroidery Machine integration.

Exposes live stitch progress, design info, and still images from a Brother
embroidery/sewing machine's open local API (see docs/api-reference.md). Exposes
entities only - no notification or alerting logic lives here on purpose; build any
"machine stopped" alert as a regular Home Assistant automation on top of the
binary_sensor/sensor entities this integration creates.
"""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_VERIFY_SSL, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import aiohttp_client
from homeassistant.util.ssl import SSLCipherList

from .api import BrotherEmbroideryApiClient
from .const import DOMAIN
from .coordinator import BrotherEmbroideryCoordinator

PLATFORMS: list[Platform] = [Platform.SENSOR, Platform.BINARY_SENSOR, Platform.CAMERA]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up one Brother embroidery/sewing machine from a config entry."""
    session = aiohttp_client.async_get_clientsession(
        hass,
        verify_ssl=entry.data.get(CONF_VERIFY_SSL, False),
        ssl_cipher=SSLCipherList.INTERMEDIATE,
    )
    client = BrotherEmbroideryApiClient(session, entry.data[CONF_HOST])
    coordinator = BrotherEmbroideryCoordinator(hass, client, entry)
    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return unloaded
