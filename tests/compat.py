"""Import test helpers from whichever Home Assistant test package is installed.

Home Assistant 2026.12 ships the official ``pytest-homeassistant`` package.
Older Home Assistant versions, like the minimum this integration supports,
are only available through ``pytest-homeassistant-custom-component``.
"""
from __future__ import annotations

try:
    from pytest_homeassistant.common import MockConfigEntry
    from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker
except ImportError:  # Home Assistant before 2026.12
    from pytest_homeassistant_custom_component.common import MockConfigEntry
    from pytest_homeassistant_custom_component.test_util.aiohttp import (
        AiohttpClientMocker,
    )

__all__ = ["AiohttpClientMocker", "MockConfigEntry"]
