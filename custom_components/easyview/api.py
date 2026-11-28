"""EasyView API client for Medtrum CGM sensors."""

from __future__ import annotations

import asyncio
import logging
import socket
from typing import Any

import aiohttp

from .const import API_TIME_OUT_SECONDS, BASE_URL, LOGIN_ENDPOINT, STATUS_ENDPOINT

_LOGGER = logging.getLogger(__name__)


class EasyViewApiClient:
    """Handles authenticated communication with the EasyView cloud API."""

    def __init__(self, username: str, password: str, session: aiohttp.ClientSession) -> None:
        self._username = username
        self._password = password
        self._session = session
        self._logged_in = False

    async def async_login(self) -> None:
        """Authenticate with EasyView and store session cookie."""
        data = {
            "apptype": "Follow",
            "user_name": self._username,
            "password": self._password,
            "platform": "google",
            "user_type": "M",
        }
        response = await _api_wrapper(
            self._session,
            method="post",
            url=f"{BASE_URL}/{LOGIN_ENDPOINT}",
            data=data,
        )
        if response.get("res") == "ERR":
            raise EasyViewApiAuthenticationError(
                "EasyView login rejected"
            )
        self._logged_in = True
        _LOGGER.debug("Logged in to EasyView")

    async def async_get_data(self) -> list[dict[str, Any]]:
        """Fetch current sensor status from EasyView."""
        if not self._logged_in:
            await self.async_login()

        for attempt in range(2):
            try:
                response = await _api_wrapper(
                    self._session, method="get", url=f"{BASE_URL}/{STATUS_ENDPOINT}"
                )
            except EasyViewApiAuthenticationError:
                self._logged_in = False
                if attempt:
                    raise
                await self.async_login()
                continue
            if response.get("res") != "ERR":
                break
            if "login" not in str(response.get("msg", "")).lower():
                raise EasyViewApiError("EasyView rejected the status request")
            self._logged_in = False
            if attempt:
                raise EasyViewApiAuthenticationError("Session rejected after login")
            await self.async_login()

        monitor_list = response.get("monitorlist")
        if not isinstance(monitor_list, list) or not monitor_list:
            raise EasyViewApiError("No monitored users found in EasyView account")

        results = []
        seen = set()
        for entry in monitor_list:
            if not isinstance(entry, dict):
                raise EasyViewApiError("Invalid monitored user response")
            username = entry.get("username")
            if not isinstance(username, str) or not username.strip():
                raise EasyViewApiError("Missing monitored user identifier")
            if username in seen:
                raise EasyViewApiError("Duplicate monitored user identifier")
            seen.add(username)
            sensor_status = entry.get("sensor_status")
            if sensor_status is None:
                continue
            if not isinstance(sensor_status, dict):
                raise EasyViewApiError("Invalid sensor status response")
            extra = entry.get("data")
            alias = extra.get("follow_alias") if isinstance(extra, dict) else None
            results.append(
                {
                    "username": username,
                    "patient_name": entry.get("alias") or entry.get("real_name") or alias or username,
                    "sensor_status": sensor_status,
                }
            )

        if not results:
            raise EasyViewApiError("No active sensors found")

        return results


async def _api_wrapper(
    session: aiohttp.ClientSession,
    method: str,
    url: str,
    data: dict | None = None,
    headers: dict | None = None,
) -> dict[str, Any]:
    """Perform an HTTP request with timeout and error handling."""
    try:
        async with asyncio.timeout(API_TIME_OUT_SECONDS):
            request = (
                session.post(url, data=data, headers=headers)
                if method == "post"
                else session.get(url, params=data, headers=headers)
            )
            async with request as response:
                _LOGGER.debug("HTTP %s status %s", method.upper(), response.status)
                if response.status in (401, 403):
                    raise EasyViewApiAuthenticationError("EasyView authentication rejected")
                response.raise_for_status()
                payload = await response.json(content_type=None)
                if not isinstance(payload, dict):
                    raise EasyViewApiError("Invalid API response")
                return payload
    except (TimeoutError, aiohttp.ClientError, socket.gaierror) as exc:
        raise EasyViewApiCommunicationError("Error fetching information") from exc
    except (ValueError, UnicodeError) as exc:
        raise EasyViewApiError("Invalid API response") from exc


class EasyViewApiError(Exception):
    """General EasyView API error."""


class EasyViewApiCommunicationError(EasyViewApiError):
    """Communication error with EasyView API."""


class EasyViewApiAuthenticationError(EasyViewApiError):
    """Authentication error with EasyView API."""
