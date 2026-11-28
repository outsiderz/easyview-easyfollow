"""Sensor platform for EasyView."""

from __future__ import annotations

import logging

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_UNIT_OF_MEASUREMENT
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import (
    DOMAIN,
    GLUCOSE_TREND_ICON,
    GLUCOSE_TREND_KEY,
    GLUCOSE_TREND_OPTIONS,
    GLUCOSE_VALUE_ICON,
    MG_DL,
    MMOL_L_TO_MG_DL,
    MMOL_L,
    SENSOR_STATUS_KEY,
    SENSOR_STATUS_OPTIONS,
)
from .coordinator import EasyViewDataUpdateCoordinator
from .device import EasyViewDevice
from .reading import finite_number, glucose_value, reading_time

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
):
    """Set up EasyView sensors."""
    coordinator = hass.data[DOMAIN][config_entry.entry_id]
    custom_unit = config_entry.data.get(CONF_UNIT_OF_MEASUREMENT, MG_DL)

    sensors = []
    for index in range(len(coordinator.data)):
        sensors.extend([
            EasyViewSensor(coordinator, index, "glucose", custom_unit),
            EasyViewSensor(coordinator, index, "trend", None),
            EasyViewSensor(coordinator, index, "status", None),
            EasyViewSensor(coordinator, index, "battery", "%"),
            EasyViewSensor(coordinator, index, "delay", "min"),
        ])

    async_add_entities(sensors)


class EasyViewSensor(EasyViewDevice, SensorEntity):
    """Sensor entity for EasyView CGM data."""

    def __init__(
        self,
        coordinator: EasyViewDataUpdateCoordinator,
        index: int,
        key: str,
        uom: str | None,
    ) -> None:
        super().__init__(coordinator, index)
        self.key = key
        self._attr_translation_key = key
        self._attr_native_unit_of_measurement = uom
        entry = coordinator.data[index]
        self._attr_unique_id = f"{entry['username']}_{key}"

        # Enum-сенсоры: тренд и статус
        if key == "trend":
            self._attr_device_class = SensorDeviceClass.ENUM
            self._attr_options = GLUCOSE_TREND_OPTIONS
        elif key == "status":
            self._attr_device_class = SensorDeviceClass.ENUM
            self._attr_options = SENSOR_STATUS_OPTIONS

    @property
    def native_value(self):
        """Return the current sensor value."""
        s = self._sensor()

        if self.key == "glucose":
            glucose_mmol = glucose_value(s)
            if glucose_mmol is None:
                return None
            if self._attr_native_unit_of_measurement == MMOL_L:
                return round(glucose_mmol, 1)
            return round(glucose_mmol * MMOL_L_TO_MG_DL)

        if self.key == "trend":
            rate = finite_number(s.get("glucoseRate"))
            return GLUCOSE_TREND_KEY.get(rate)

        if self.key == "status":
            status_code = finite_number(s.get("status"))
            return SENSOR_STATUS_KEY.get(status_code)

        if self.key == "battery":
            value = finite_number(s.get("batteryPercent"))
            if value is not None and 0 <= value <= 1:
                return round(value * 100)

        if self.key == "delay":
            last_update = reading_time(s.get("updateTime"))
            if last_update is not None:
                delta = dt_util.utcnow() - last_update
                return max(0, int(delta.total_seconds() / 60))

        return None

    @property
    def icon(self):
        """Return the appropriate trend icon for glucose sensors."""
        if self.key in ("glucose", "trend"):
            rate = finite_number(self._sensor().get("glucoseRate"))
            return GLUCOSE_TREND_ICON.get(rate, GLUCOSE_VALUE_ICON)
        if self.key == "battery":
            return "mdi:battery"
        if self.key == "status":
            return "mdi:heart-pulse"
        return GLUCOSE_VALUE_ICON

    @property
    def extra_state_attributes(self):
        """Return extra attributes for the glucose sensor."""
        if self.key != "glucose":
            return {}
        s = self._sensor()
        update_time = reading_time(s.get("updateTime"))
        return {
            "sensor_id": s.get("sensorId"),
            "serial": s.get("serial"),
            "sequence": s.get("sequence"),
            "device_type": s.get("deviceType"),
            "last_update": update_time.isoformat() if update_time else None,
        }
