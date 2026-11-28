"""Base device entity for EasyView integration."""

from __future__ import annotations

import logging

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import ATTRIBUTION, DOMAIN, NAME, VERSION
from .coordinator import EasyViewDataUpdateCoordinator
from .reading import patient_status

_LOGGER = logging.getLogger(__name__)


class EasyViewDevice(CoordinatorEntity):
    """Base entity representing a Medtrum EasyView CGM user."""

    _attr_has_entity_name = True
    _attr_attribution = ATTRIBUTION

    def __init__(self, coordinator: EasyViewDataUpdateCoordinator, index: int) -> None:
        """Initialize the base device entity."""
        entry = coordinator.data[index]
        self._username = entry["username"]
        super().__init__(coordinator, context=self._username)
        sensor = entry["sensor_status"]
        unique_device_id = entry["username"]        # email — для identifiers и unique_id
        display_name = entry.get("patient_name") or entry["username"]   # имя пациента
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, unique_device_id)},
            name=display_name,
            model=sensor.get("deviceType", "Medtrum CGM"),
            manufacturer=NAME,
            sw_version=VERSION,
        )
    @property
    def available(self) -> bool:
        """Mark disappeared patients unavailable rather than reassign readings."""
        return super().available and patient_status(
            self.coordinator.data or [], self._username
        ) is not None

    def _sensor(self) -> dict:
        """Return only this patient's sensor status."""
        return patient_status(self.coordinator.data or [], self._username) or {}
