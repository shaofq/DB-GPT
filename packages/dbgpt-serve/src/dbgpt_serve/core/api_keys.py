"""Shared API key authentication helpers for serve endpoints."""

from functools import cache
from typing import List, Optional

from fastapi import HTTPException
from fastapi.security.http import HTTPAuthorizationCredentials, HTTPBearer

get_bearer_token = HTTPBearer(auto_error=False)


@cache
def parse_api_keys(api_keys: str) -> List[str]:
    """Parse the string api keys to a list

    Args:
        api_keys (str): The string api keys

    Returns:
        List[str]: The list of api keys
    """
    if not api_keys:
        return []
    return [key.strip() for key in api_keys.split(",")]


def validate_api_key(
    auth: Optional[HTTPAuthorizationCredentials], api_keys: Optional[str]
) -> Optional[str]:
    """Validate the bearer token against the configured api keys

    If no api key is configured, allow all.

    Args:
        auth (Optional[HTTPAuthorizationCredentials]): The bearer credentials of the
            request
        api_keys (Optional[str]): The comma separated api keys of the serve config

    Returns:
        Optional[str]: The validated token, None if no api key is configured

    Raises:
        HTTPException: 401 if the token is missing or unknown
    """
    if not api_keys:
        # api_keys not set; allow all
        return None
    valid_keys = parse_api_keys(api_keys)
    token = auth.credentials if auth else None
    if token not in valid_keys:
        raise HTTPException(
            status_code=401,
            detail={
                "error": {
                    "message": "",
                    "type": "invalid_request_error",
                    "param": None,
                    "code": "invalid_api_key",
                }
            },
        )
    return token
