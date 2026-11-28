"""Config flow for the Brother Embroidery Machine integration."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_HOST, CONF_VERIFY_SSL
from homeassistant.helpers import aiohttp_client
from homeassistant.helpers.selector import BooleanSelector
from homeassistant.util.ssl import SSLCipherList

from .api import BrotherEmbroideryApiClient, BrotherEmbroideryApiError
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

STEP_USER_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_HOST): str,
        vol.Optional(CONF_VERIFY_SSL, default=False): BooleanSelector(),
    }
)


class BrotherEmbroideryConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle adding one Brother embroidery/sewing machine.

    v1 is manual-IP-entry only. Brother's own app finds machines via an SNMP
    broadcast, not one of Home Assistant's built-in discovery protocols
    (zeroconf/SSDP/dhcp) - writing that discovery step is a deliberate fast-follow,
    not in this flow yet.
    """

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            session = aiohttp_client.async_get_clientsession(
                self.hass,
                verify_ssl=user_input[CONF_VERIFY_SSL],
                ssl_cipher=SSLCipherList.INTERMEDIATE,
            )
            client = BrotherEmbroideryApiClient(session, user_input[CONF_HOST])
            try:
                info = await client.async_get_info()
            except BrotherEmbroideryApiError:
                _LOGGER.debug("Couldn't reach %s", user_input[CONF_HOST], exc_info=True)
                errors["base"] = "cannot_connect"
            else:
                serial = info.get("serial")
                if not serial:
                    errors["base"] = "cannot_connect"
                else:
                    # The machine's serial is the unique_id - this is what lets two
                    # different Brother machines coexist as separate entries while
                    # blocking a duplicate add of the same physical one.
                    await self.async_set_unique_id(serial)
                    self._abort_if_unique_id_configured()
                    return self.async_create_entry(
                        title=info.get("name") or user_input[CONF_HOST],
                        data={**user_input, "info": info},
                    )

        return self.async_show_form(
            step_id="user", data_schema=STEP_USER_DATA_SCHEMA, errors=errors
        )
