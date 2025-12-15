from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Dict, List

try:
    import requests  # type: ignore
except Exception:
    requests = None

from backend.config import config
from backend.infrastructure.achievement_definitions import ACHIEVEMENTS

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class PlatformToken:
    access_token: str
    token_type: str = "Bearer"


def _ensure_http_client_available() -> None:
    if requests is None:
        raise RuntimeError(
            "The 'requests' package is required to sync achievements to the platform. "
            "Install it with: pip install requests"
        )


def fetch_platform_token() -> PlatformToken:
    _ensure_http_client_available()

    if not config.PLATFORM_TOKEN_URL:
        raise RuntimeError("PLATFORM_TOKEN_URL is not set; cannot authenticate to platform")
    if not config.PLATFORM_USERNAME or not config.PLATFORM_PASSWORD:
        raise RuntimeError("PLATFORM_USERNAME/PLATFORM_PASSWORD not set; cannot authenticate to platform")

    data = {
        "grant_type": "password",
        "client_id": config.PLATFORM_CLIENT_ID,
        "username": config.PLATFORM_USERNAME,
        "password": config.PLATFORM_PASSWORD,
    }
    if config.PLATFORM_CLIENT_SECRET:
        data["client_secret"] = config.PLATFORM_CLIENT_SECRET

    logger.info("Authenticating to platform token endpoint [%s] as user [%s]",
                config.PLATFORM_TOKEN_URL, config.PLATFORM_USERNAME)

    resp = requests.post(config.PLATFORM_TOKEN_URL, data=data, timeout=15)
    if resp.status_code >= 400:
        raise RuntimeError(f"Failed to fetch platform token (status={resp.status_code}). Response: {resp.text}")

    payload = resp.json()
    access_token = payload.get("access_token")
    token_type = payload.get("token_type", "Bearer")
    if not access_token:
        raise RuntimeError(f"Token endpoint did not return access_token. Response: {payload}")

    return PlatformToken(access_token=access_token, token_type=token_type)


def _map_achievement_type(raw: str) -> str:
    raw_lower = (raw or "").lower()
    if raw_lower == "binary":
        return "BINARY"
    if raw_lower == "cumulative":
        return "CUMULATIVE"
    return raw.upper()


def build_bulk_payload() -> Dict[str, Any]:
    achievements: List[Dict[str, Any]] = []
    for _, definition in ACHIEVEMENTS.items():
        achievements.append(
            {
                "achievementKey": definition.achievement_id,
                "name": definition.name,
                "description": definition.description,
                "achievementType": _map_achievement_type(definition.achievement_type),
                "targetValue": definition.target_value,
                "iconUrl": definition.icon_url,
                "points": definition.points,
            }
        )
    return {"achievements": achievements}


def sync_achievements_to_platform() -> None:
    if not config.PLATFORM_SYNC_ACHIEVEMENTS:
        logger.info("Platform achievement sync disabled (PLATFORM_SYNC_ACHIEVEMENTS=false)")
        return

    _ensure_http_client_available()

    token = fetch_platform_token()
    payload = build_bulk_payload()

    path = config.PLATFORM_ACHIEVEMENTS_BULK_PATH.format(game_id=config.GAME_ID)
    url = f"{config.PLATFORM_BASE_URL}{path}"

    logger.info("Publishing [%s] achievements to platform endpoint [%s] for game [%s]",
                len(payload.get("achievements", [])), url, config.GAME_ID)

    headers = {
        "Authorization": f"{token.token_type} {token.access_token}",
        "Content-Type": "application/json",
    }

    resp = requests.post(url, headers=headers, json=payload, timeout=30)
    if resp.status_code >= 400:
        raise RuntimeError(f"Failed to publish achievements (status={resp.status_code}). Response: {resp.text}")

    logger.info("✅ Platform achievements sync completed successfully (status=%s)", resp.status_code)
