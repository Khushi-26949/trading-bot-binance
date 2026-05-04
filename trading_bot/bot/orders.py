"""
Order placement logic — sits between the CLI and the raw BinanceClient.

Responsibilities:
- Call client.place_order() with clean params
- Format the exchange response into a human-readable summary
- Log every outcome at the right severity
"""

from typing import Optional

from .client import BinanceClient, BinanceAPIError
from .logging_config import setup_logger

logger = setup_logger("trading_bot.orders")


# ── Response formatter ───────────────────────────────────────────────────────

def format_order_response(response: dict) -> str:
    """
    Turn a raw Binance order response dict into a formatted display string.
    Handles both MARKET and LIMIT/STOP_MARKET response shapes.
    """
    lines = [
        "",
        "╔══════════════════════════════════════════════════════╗",
        "║              ORDER RESPONSE DETAILS                 ║",
        "╚══════════════════════════════════════════════════════╝",
    ]

    def row(label: str, value) -> str:
        return f"  {label:<22}: {value}"

    lines.append(row("Order ID", response.get("orderId", "N/A")))
    lines.append(row("Client Order ID", response.get("clientOrderId", "N/A")))
    lines.append(row("Symbol", response.get("symbol", "N/A")))
    lines.append(row("Side", response.get("side", "N/A")))
    lines.append(row("Type", response.get("type", "N/A")))
    lines.append(row("Status", response.get("status", "N/A")))
    lines.append(row("Original Qty", response.get("origQty", "N/A")))
    lines.append(row("Executed Qty", response.get("executedQty", "N/A")))
    lines.append(row("Avg Price", response.get("avgPrice", "0") or "N/A"))
    lines.append(row("Price", response.get("price", "0") or "N/A (market)"))
    lines.append(row("Stop Price", response.get("stopPrice", "N/A")))
    lines.append(row("Time In Force", response.get("timeInForce", "N/A")))
    lines.append(row("Reduce Only", response.get("reduceOnly", False)))

    update_time = response.get("updateTime")
    if update_time:
        from datetime import datetime, timezone
        ts = datetime.fromtimestamp(update_time / 1000, tz=timezone.utc).strftime(
            "%Y-%m-%d %H:%M:%S UTC"
        )
        lines.append(row("Update Time", ts))

    lines.append("  " + "─" * 50)
    status = response.get("status", "")
    if status in ("FILLED", "PARTIALLY_FILLED"):
        lines.append("  ✅  ORDER PLACED SUCCESSFULLY")
    elif status in ("NEW",):
        lines.append("  📋  ORDER ACCEPTED (waiting to fill)")
    else:
        lines.append(f"  ℹ️   ORDER STATUS: {status}")
    lines.append("")

    return "\n".join(lines)


# ── Order request summary ─────────────────────────────────────────────────────

def format_order_request(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: Optional[str] = None,
    stop_price: Optional[str] = None,
) -> str:
    """Pretty-print the order details before sending."""
    lines = [
        "",
        "╔══════════════════════════════════════════════════════╗",
        "║              ORDER REQUEST SUMMARY                  ║",
        "╚══════════════════════════════════════════════════════╝",
    ]

    def row(label: str, value) -> str:
        return f"  {label:<20}: {value}"

    lines.append(row("Symbol", symbol))
    lines.append(row("Side", side))
    lines.append(row("Order Type", order_type))
    lines.append(row("Quantity", quantity))
    if price:
        lines.append(row("Limit Price", price))
    if stop_price:
        lines.append(row("Stop Price", stop_price))
    lines.append("")
    return "\n".join(lines)


# ── Main order functions ──────────────────────────────────────────────────────

def place_market_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    quantity: str,
) -> dict:
    """Place a MARKET order."""
    logger.info("Submitting MARKET order: %s %s qty=%s", side, symbol, quantity)
    try:
        response = client.place_order(
            symbol=symbol,
            side=side,
            type="MARKET",
            quantity=quantity,
        )
        logger.info(
            "MARKET order SUCCESS | orderId=%s status=%s executedQty=%s avgPrice=%s",
            response.get("orderId"),
            response.get("status"),
            response.get("executedQty"),
            response.get("avgPrice"),
        )
        return response
    except BinanceAPIError as exc:
        logger.error("MARKET order FAILED | %s", exc)
        raise
    except Exception as exc:
        logger.error("Unexpected error placing MARKET order: %s", exc)
        raise


def place_limit_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    quantity: str,
    price: str,
    time_in_force: str = "GTC",
) -> dict:
    """Place a LIMIT order (Good-Till-Cancelled by default)."""
    logger.info(
        "Submitting LIMIT order: %s %s qty=%s price=%s TIF=%s",
        side, symbol, quantity, price, time_in_force,
    )
    try:
        response = client.place_order(
            symbol=symbol,
            side=side,
            type="LIMIT",
            quantity=quantity,
            price=price,
            timeInForce=time_in_force,
        )
        logger.info(
            "LIMIT order SUCCESS | orderId=%s status=%s",
            response.get("orderId"),
            response.get("status"),
        )
        return response
    except BinanceAPIError as exc:
        logger.error("LIMIT order FAILED | %s", exc)
        raise
    except Exception as exc:
        logger.error("Unexpected error placing LIMIT order: %s", exc)
        raise


def place_stop_market_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    quantity: str,
    stop_price: str,
) -> dict:
    """Place a STOP_MARKET order (bonus order type)."""
    logger.info(
        "Submitting STOP_MARKET order: %s %s qty=%s stopPrice=%s",
        side, symbol, quantity, stop_price,
    )
    try:
        response = client.place_order(
            symbol=symbol,
            side=side,
            type="STOP_MARKET",
            quantity=quantity,
            stopPrice=stop_price,
        )
        logger.info(
            "STOP_MARKET order SUCCESS | orderId=%s status=%s",
            response.get("orderId"),
            response.get("status"),
        )
        return response
    except BinanceAPIError as exc:
        logger.error("STOP_MARKET order FAILED | %s", exc)
        raise
    except Exception as exc:
        logger.error("Unexpected error placing STOP_MARKET order: %s", exc)
        raise
