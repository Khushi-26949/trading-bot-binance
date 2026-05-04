"""
Binance Futures Testnet REST client.

Handles:
- HMAC-SHA256 request signing
- Timestamping
- Structured error handling
- Request / response logging
"""

import hashlib
import hmac
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests

from .logging_config import setup_logger

# ── Constants ───────────────────────────────────────────────────────────────
BASE_URL = "https://testnet.binancefuture.com"
ORDER_ENDPOINT = "/fapi/v1/order"
ACCOUNT_ENDPOINT = "/fapi/v2/account"
EXCHANGE_INFO_ENDPOINT = "/fapi/v1/exchangeInfo"

REQUEST_TIMEOUT = 10  # seconds

logger = setup_logger("trading_bot.client")


class BinanceAPIError(Exception):
    """Raised when Binance returns a non-2xx response or an error payload."""

    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message
        super().__init__(f"[Binance Error {code}] {message}")


class BinanceClient:
    """Thin wrapper around the Binance Futures Testnet REST API."""

    def __init__(self, api_key: str, api_secret: str):
        if not api_key or not api_secret:
            raise ValueError("API key and secret must not be empty.")
        self._api_key = api_key
        self._api_secret = api_secret.encode()

        self._session = requests.Session()
        self._session.headers.update(
            {
                "X-MBX-APIKEY": self._api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )

    # ── Private helpers ──────────────────────────────────────────────────────

    def _timestamp(self) -> int:
        return int(time.time() * 1000)

    def _sign(self, params: Dict[str, Any]) -> str:
        """Generate HMAC-SHA256 signature for the given param dict."""
        query = urlencode(params)
        signature = hmac.new(
            self._api_secret, query.encode(), hashlib.sha256
        ).hexdigest()
        return signature

    def _request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        signed: bool = True,
    ) -> Dict[str, Any]:
        """
        Execute an HTTP request, optionally signing it.

        Returns the parsed JSON response dict.
        Raises BinanceAPIError on API-level failures.
        Raises requests.RequestException on network-level failures.
        """
        params = params or {}

        if signed:
            params["timestamp"] = self._timestamp()
            params["signature"] = self._sign(params)

        url = BASE_URL + endpoint

        logger.debug("→ %s %s | params: %s", method.upper(), endpoint, params)

        try:
            if method.upper() == "GET":
                resp = self._session.get(url, params=params, timeout=REQUEST_TIMEOUT)
            elif method.upper() == "POST":
                resp = self._session.post(url, data=params, timeout=REQUEST_TIMEOUT)
            elif method.upper() == "DELETE":
                resp = self._session.delete(url, params=params, timeout=REQUEST_TIMEOUT)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")

        except requests.exceptions.ConnectionError as exc:
            logger.error("Network connection error: %s", exc)
            raise
        except requests.exceptions.Timeout as exc:
            logger.error("Request timed out after %ss: %s", REQUEST_TIMEOUT, exc)
            raise
        except requests.exceptions.RequestException as exc:
            logger.error("Unexpected network error: %s", exc)
            raise

        # ── Parse response ───────────────────────────────────────────────────
        try:
            data = resp.json()
        except ValueError:
            logger.error("Non-JSON response (status %s): %s", resp.status_code, resp.text[:500])
            resp.raise_for_status()
            return {}

        logger.debug("← %s %s | %s", resp.status_code, endpoint, data)

        # Binance uses HTTP 200 even for logical errors; check 'code' field.
        if isinstance(data, dict) and "code" in data and data["code"] < 0:
            logger.error("Binance API error %s: %s", data["code"], data.get("msg", ""))
            raise BinanceAPIError(code=data["code"], message=data.get("msg", "Unknown error"))

        if not resp.ok:
            logger.error("HTTP %s for %s: %s", resp.status_code, endpoint, data)
            resp.raise_for_status()

        return data

    # ── Public API methods ───────────────────────────────────────────────────

    def place_order(self, **kwargs) -> Dict[str, Any]:
        """
        Place a futures order.

        Required kwargs: symbol, side, type, quantity
        Optional kwargs: price, stopPrice, timeInForce, reduceOnly, closePosition
        """
        params: Dict[str, Any] = {
            "symbol": kwargs["symbol"],
            "side": kwargs["side"],
            "type": kwargs["type"],
            "quantity": kwargs["quantity"],
        }

        if kwargs.get("price"):
            params["price"] = kwargs["price"]
            params.setdefault("timeInForce", "GTC")

        if kwargs.get("stopPrice"):
            params["stopPrice"] = kwargs["stopPrice"]

        if kwargs.get("timeInForce"):
            params["timeInForce"] = kwargs["timeInForce"]

        if kwargs.get("reduceOnly"):
            params["reduceOnly"] = "true"

        logger.info(
            "Placing %s %s order | symbol=%s qty=%s price=%s",
            params["side"],
            params["type"],
            params["symbol"],
            params["quantity"],
            params.get("price", "MARKET"),
        )

        return self._request("POST", ORDER_ENDPOINT, params=params, signed=True)

    def get_account(self) -> Dict[str, Any]:
        """Fetch account information (balance, positions, etc.)."""
        return self._request("GET", ACCOUNT_ENDPOINT, signed=True)

    def get_exchange_info(self) -> Dict[str, Any]:
        """Fetch exchange info (symbol filters, precision, etc.). No auth needed."""
        return self._request("GET", EXCHANGE_INFO_ENDPOINT, signed=False)
