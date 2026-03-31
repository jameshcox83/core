"""ViCare helpers functions."""

from __future__ import annotations

from collections.abc import Callable, Mapping
import logging
from typing import Any

from PyViCare.PyViCare import PyViCare
from PyViCare.PyViCareDevice import Device as PyViCareDevice
from PyViCare.PyViCareHeatingDevice import (
    HeatingDeviceWithComponent as PyViCareHeatingDeviceComponent,
)
from PyViCare.PyViCareUtils import (
    PyViCareDeviceCommunicationError,
    PyViCareInternalServerError,
    PyViCareInvalidDataError,
    PyViCareNotSupportedFeatureError,
    PyViCareRateLimitError,
)
import requests

from homeassistant.const import CONF_CLIENT_ID, CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import STORAGE_DIR

from .const import DEFAULT_CACHE_DURATION, VICARE_TOKEN_FILENAME

_LOGGER = logging.getLogger(__name__)
_PAID_FEATURE_ERROR = "PACKAGE_NOT_PAID_FOR"


def login(
    hass: HomeAssistant,
    entry_data: Mapping[str, Any],
    cache_duration=DEFAULT_CACHE_DURATION,
) -> PyViCare:
    """Login via PyVicare API."""
    vicare_api = PyViCare()
    vicare_api.setCacheDuration(cache_duration)
    vicare_api.initWithCredentials(
        entry_data[CONF_USERNAME],
        entry_data[CONF_PASSWORD],
        entry_data[CONF_CLIENT_ID],
        hass.config.path(STORAGE_DIR, VICARE_TOKEN_FILENAME),
    )
    return vicare_api


def _is_paid_feature_error(err: PyViCareInvalidDataError) -> bool:
    """Return True if the API rejected access to a paid feature."""
    if not err.args:
        return False

    payload = err.args[0]
    return isinstance(payload, dict) and payload.get("errorType") == _PAID_FEATURE_ERROR


def _log_skipped_feature(name: str, err: PyViCareInvalidDataError) -> None:
    """Log when a feature is skipped because the API blocks access."""
    if _is_paid_feature_error(err):
        _LOGGER.debug("Skipping paid ViCare feature %s: %s", name, err)
    else:
        _LOGGER.debug("Invalid data from Vicare server for %s: %s", name, err)


def get_device_serial(device: PyViCareDevice) -> str | None:
    """Get device serial for device if supported."""
    try:
        return device.getSerial()
    except PyViCareNotSupportedFeatureError:
        _LOGGER.debug("Device does not offer a 'device.serial' data point")
    except PyViCareRateLimitError as limit_exception:
        _LOGGER.debug("Vicare API rate limit exceeded: %s", limit_exception)
    except PyViCareInvalidDataError as invalid_data_exception:
        _log_skipped_feature("device.serial", invalid_data_exception)
    except PyViCareDeviceCommunicationError as comm_exception:
        _LOGGER.debug("Device communication error: %s", comm_exception)
    except PyViCareInternalServerError as server_exception:
        _LOGGER.debug("Vicare server error: %s", server_exception)
    except requests.exceptions.ConnectionError:
        _LOGGER.debug("Unable to retrieve data from ViCare server")
    except ValueError:
        _LOGGER.debug("Unable to decode data from ViCare server")
    return None


def is_supported(
    name: str,
    getter: Callable[[PyViCareDevice], Any],
    vicare_device,
) -> bool:
    """Check if the PyViCare device supports the requested sensor."""
    try:
        getter(vicare_device)
    except PyViCareNotSupportedFeatureError:
        _LOGGER.debug("Feature not supported %s", name)
        return False
    except PyViCareInvalidDataError as invalid_data_exception:
        _log_skipped_feature(name, invalid_data_exception)
        return False
    except AttributeError as error:
        _LOGGER.debug("Feature not supported %s: %s", name, error)
        return False
    _LOGGER.debug("Found entity %s", name)
    return True


def get_burners(device: PyViCareDevice) -> list[PyViCareHeatingDeviceComponent]:
    """Return the list of burners."""
    try:
        return device.burners
    except PyViCareNotSupportedFeatureError:
        _LOGGER.debug("No burners found")
    except PyViCareInvalidDataError as invalid_data_exception:
        _log_skipped_feature("burners", invalid_data_exception)
    except AttributeError as error:
        _LOGGER.debug("No burners found: %s", error)
    return []


def get_circuits(device: PyViCareDevice) -> list[PyViCareHeatingDeviceComponent]:
    """Return the list of circuits."""
    try:
        return device.circuits
    except PyViCareNotSupportedFeatureError:
        _LOGGER.debug("No circuits found")
    except PyViCareInvalidDataError as invalid_data_exception:
        _log_skipped_feature("circuits", invalid_data_exception)
    except AttributeError as error:
        _LOGGER.debug("No circuits found: %s", error)
    return []


def get_compressors(device: PyViCareDevice) -> list[PyViCareHeatingDeviceComponent]:
    """Return the list of compressors."""
    try:
        return device.compressors
    except PyViCareNotSupportedFeatureError:
        _LOGGER.debug("No compressors found")
    except PyViCareInvalidDataError as invalid_data_exception:
        _log_skipped_feature("compressors", invalid_data_exception)
    except AttributeError as error:
        _LOGGER.debug("No compressors found: %s", error)
    return []


def get_condensers(device: PyViCareDevice) -> list[PyViCareHeatingDeviceComponent]:
    """Return the list of condensers."""
    try:
        return device.condensors
    except PyViCareNotSupportedFeatureError:
        _LOGGER.debug("No condensers found")
    except PyViCareInvalidDataError as invalid_data_exception:
        _log_skipped_feature("condensers", invalid_data_exception)
    except AttributeError as error:
        _LOGGER.debug("No condensers found: %s", error)
    return []


def get_evaporators(device: PyViCareDevice) -> list[PyViCareHeatingDeviceComponent]:
    """Return the list of evaporators."""
    try:
        return device.evaporators
    except PyViCareNotSupportedFeatureError:
        _LOGGER.debug("No evaporators found")
    except PyViCareInvalidDataError as invalid_data_exception:
        _log_skipped_feature("evaporators", invalid_data_exception)
    except AttributeError as error:
        _LOGGER.debug("No evaporators found: %s", error)
    return []


def get_inverters(device: PyViCareDevice) -> list[PyViCareHeatingDeviceComponent]:
    """Return the list of inverters."""
    try:
        return device.inverters
    except PyViCareNotSupportedFeatureError:
        _LOGGER.debug("No inverters found")
    except PyViCareInvalidDataError as invalid_data_exception:
        _log_skipped_feature("inverters", invalid_data_exception)
    except AttributeError as error:
        _LOGGER.debug("No inverters found: %s", error)
    return []


def filter_state(state: str) -> str | None:
    """Return the state if not 'nothing' or 'unknown'."""
    return None if state in ("nothing", "unknown") else state


def normalize_state(state: str) -> str:
    """Return the state with underscores instead of hyphens."""
    return state.replace("-", "_")
