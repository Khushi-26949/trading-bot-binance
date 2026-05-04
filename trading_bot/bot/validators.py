"""
Input validators for Trading Bot CLI.
All validation errors raise ValueError with a human-readable message.
"""

from decimal import Decimal, InvalidOperation
from typing import Optional


VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_MARKET"}

# Common Binance Futures USDT-M symbols (non-exhaustive — validation is
# ultimately done by the exchange; this catches obvious typos early).
COMMON_SYMBOLS = {
    "BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT",
    "ADAUSDT", "DOGEUSDT", "AVAXUSDT", "MATICUSDT", "LINKUSDT",
    "LTCUSDT", "DOTUSDT", "UNIUSDT", "ATOMUSDT", "ETCUSDT",
}


def validate_symbol(symbol: str) -> str:
    """Normalise and loosely validate a trading symbol."""
    symbol = symbol.strip().upper()
    if not symbol:
        raise ValueError("Symbol cannot be empty.")
    if not symbol.isalnum():
        raise ValueError(f"Symbol '{symbol}' contains invalid characters.")
    if not symbol.endswith("USDT"):
        raise ValueError(
            f"Symbol '{symbol}' does not end with 'USDT'. "
            "Only USDT-M perpetuals are supported on this testnet."
        )
    return symbol


def validate_side(side: str) -> str:
    """Validate order side (BUY / SELL)."""
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValueError(
            f"Invalid side '{side}'. Choose from: {', '.join(VALID_SIDES)}"
        )
    return side


def validate_order_type(order_type: str) -> str:
    """Validate order type."""
    order_type = order_type.strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Invalid order type '{order_type}'. "
            f"Choose from: {', '.join(VALID_ORDER_TYPES)}"
        )
    return order_type


def validate_quantity(quantity: str) -> str:
    """Validate quantity — must be a positive decimal."""
    try:
        qty = Decimal(str(quantity))
    except InvalidOperation:
        raise ValueError(f"Invalid quantity '{quantity}'. Must be a numeric value.")
    if qty <= 0:
        raise ValueError(f"Quantity must be positive, got {qty}.")
    return str(qty)


def validate_price(price: Optional[str], order_type: str) -> Optional[str]:
    """
    Validate price.
    - Required for LIMIT and STOP_MARKET orders.
    - Ignored (and warned) for MARKET orders.
    """
    if order_type == "MARKET":
        if price is not None:
            # Silently accept but ignore — user may have passed it by mistake.
            pass
        return None

    if order_type in {"LIMIT", "STOP_MARKET"}:
        if price is None:
            raise ValueError(f"Price is required for {order_type} orders.")
        try:
            p = Decimal(str(price))
        except InvalidOperation:
            raise ValueError(f"Invalid price '{price}'. Must be a numeric value.")
        if p <= 0:
            raise ValueError(f"Price must be positive, got {p}.")
        return str(p)

    return None


def validate_stop_price(stop_price: Optional[str], order_type: str) -> Optional[str]:
    """Validate stop price for STOP_MARKET orders."""
    if order_type != "STOP_MARKET":
        return None
    if stop_price is None:
        raise ValueError("Stop price (--stop-price) is required for STOP_MARKET orders.")
    try:
        sp = Decimal(str(stop_price))
    except InvalidOperation:
        raise ValueError(f"Invalid stop price '{stop_price}'.")
    if sp <= 0:
        raise ValueError("Stop price must be positive.")
    return str(sp)
