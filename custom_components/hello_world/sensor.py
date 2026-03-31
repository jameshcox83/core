"""Sensor platform for hello_world."""

from __future__ import annotations

from datetime import timedelta

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import DEFAULT_NAME

SCAN_INTERVAL = timedelta(seconds=120)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up hello_world sensor from a config entry."""
    async_add_entities([HelloWorldSensor(entry.entry_id)])


class HelloWorldSensor(SensorEntity):
    """Representation of the hello_world sensor."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:clock-outline"

    def __init__(self, entry_id: str) -> None:
        """Initialize the sensor."""
        self._attr_unique_id = f"{entry_id}_hello_world"
        self._attr_name = DEFAULT_NAME
        self._attr_native_value = "Starting up"

    async def async_update(self) -> None:
        """Fetch new state data for the sensor."""
        self._attr_native_value = dt_util.now().strftime("%Y-%m-%d %H:%M:%S")
