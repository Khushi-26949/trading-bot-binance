#!/usr/bin/env python3
"""
cli.py — CLI entry point for the Binance Futures Testnet Trading Bot.

Usage examples:
    # Market BUY
    python cli.py place-order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

    # Limit SELL
    python cli.py place-order --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.01 --price 3500

    # Stop-Market BUY (bonus)
    python cli.py place-order --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --stop-price 70000

    # Interactive mode (no flags needed)
    python cli.py interactive

    # Account info
    python cli.py account
"""

import os
import sys

import click
from dotenv import load_dotenv

from bot.client import BinanceClient, BinanceAPIError
from bot.logging_config import setup_logger
from bot.orders import (
    format_order_request,
    format_order_response,
    place_limit_order,
    place_market_order,
    place_stop_market_order,
)
from bot.validators import (
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_stop_price,
    validate_symbol,
)

load_dotenv()

logger = setup_logger("trading_bot.cli")

# ── ANSI helpers ──────────────────────────────────────────────────────────────
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
CYAN = "\033[96m"
BOLD = "\033[1m"
RESET = "\033[0m"

BANNER = f"""
{CYAN}{BOLD}
  ████████╗██████╗  █████╗ ██████╗ ██╗███╗   ██╗ ██████╗     ██████╗  ██████╗ ████████╗
  ╚══██╔══╝██╔══██╗██╔══██╗██╔══██╗██║████╗  ██║██╔════╝     ██╔══██╗██╔═══██╗╚══██╔══╝
     ██║   ██████╔╝███████║██║  ██║██║██╔██╗ ██║██║  ███╗    ██████╔╝██║   ██║   ██║
     ██║   ██╔══██╗██╔══██║██║  ██║██║██║╚██╗██║██║   ██║    ██╔══██╗██║   ██║   ██║
     ██║   ██║  ██║██║  ██║██████╔╝██║██║ ╚████║╚██████╔╝    ██████╔╝╚██████╔╝   ██║
     ╚═╝   ╚═╝  ╚═╝╚═╝  ╚═╝╚═════╝ ╚═╝╚═╝  ╚═══╝ ╚═════╝     ╚═════╝  ╚═════╝    ╚═╝
{RESET}{YELLOW}               Binance Futures Testnet (USDT-M) | by PrimeTrade Applicant{RESET}
"""


def _get_client() -> BinanceClient:
    """Load API credentials from environment and return a configured client."""
    api_key = os.environ.get("BINANCE_API_KEY", "").strip()
    api_secret = os.environ.get("BINANCE_API_SECRET", "").strip()

    if not api_key or not api_secret:
        click.echo(
            f"\n{RED}ERROR: BINANCE_API_KEY and BINANCE_API_SECRET must be set.\n"
            f"Create a .env file or export them as environment variables.{RESET}\n"
        )
        logger.error("Missing API credentials — check .env or environment variables.")
        sys.exit(1)

    return BinanceClient(api_key=api_key, api_secret=api_secret)


def _dispatch_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price,
    stop_price,
):
    """Route the order to the correct placement function and print results."""
    # ── Validate all inputs ───────────────────────────────────────────────────
    try:
        symbol = validate_symbol(symbol)
        side = validate_side(side)
        order_type = validate_order_type(order_type)
        quantity = validate_quantity(quantity)
        price = validate_price(price, order_type)
        stop_price = validate_stop_price(stop_price, order_type)
    except ValueError as exc:
        click.echo(f"\n{RED}Validation Error: {exc}{RESET}\n")
        logger.warning("Validation failed: %s", exc)
        sys.exit(1)

    # ── Print request summary ─────────────────────────────────────────────────
    click.echo(
        format_order_request(symbol, side, order_type, quantity, price, stop_price)
    )

    # ── Place order ───────────────────────────────────────────────────────────
    try:
        if order_type == "MARKET":
            response = place_market_order(client, symbol, side, quantity)
        elif order_type == "LIMIT":
            response = place_limit_order(client, symbol, side, quantity, price)
        elif order_type == "STOP_MARKET":
            response = place_stop_market_order(client, symbol, side, quantity, stop_price)
        else:
            click.echo(f"{RED}Unsupported order type: {order_type}{RESET}")
            sys.exit(1)

    except BinanceAPIError as exc:
        click.echo(f"\n{RED}❌  Binance API Error [{exc.code}]: {exc.message}{RESET}\n")
        sys.exit(1)
    except Exception as exc:
        click.echo(f"\n{RED}❌  Unexpected Error: {exc}{RESET}\n")
        sys.exit(1)

    # ── Print response ────────────────────────────────────────────────────────
    click.echo(format_order_response(response))
    click.echo(f"{GREEN}{BOLD}✅  Order submitted successfully!{RESET}\n")


# ── CLI group ─────────────────────────────────────────────────────────────────

@click.group()
def cli():
    """Binance Futures Testnet Trading Bot — place MARKET, LIMIT, and STOP_MARKET orders."""
    click.echo(BANNER)


# ── place-order command ───────────────────────────────────────────────────────

@cli.command("place-order")
@click.option("--symbol",     required=True,  help="Trading pair, e.g. BTCUSDT")
@click.option("--side",       required=True,  type=click.Choice(["BUY", "SELL"], case_sensitive=False), help="Order side")
@click.option("--type",  "order_type",
              required=True,  type=click.Choice(["MARKET", "LIMIT", "STOP_MARKET"], case_sensitive=False), help="Order type")
@click.option("--quantity",   required=True,  help="Order quantity (e.g. 0.001)")
@click.option("--price",      default=None,   help="Limit price (required for LIMIT orders)")
@click.option("--stop-price", default=None,   help="Stop trigger price (required for STOP_MARKET)")
def place_order(symbol, side, order_type, quantity, price, stop_price):
    """Place a single order on Binance Futures Testnet."""
    client = _get_client()
    _dispatch_order(client, symbol, side, order_type, quantity, price, stop_price)


# ── interactive command ───────────────────────────────────────────────────────

@cli.command("interactive")
def interactive():
    """Launch interactive prompt mode — guided step-by-step order entry."""
    client = _get_client()

    click.echo(f"\n{CYAN}{BOLD}=== Interactive Order Entry ==={RESET}\n")
    click.echo("Type your inputs below. Press Ctrl+C to exit at any time.\n")

    try:
        # Symbol
        while True:
            symbol = click.prompt(f"{YELLOW}Symbol (e.g. BTCUSDT){RESET}").strip()
            try:
                symbol = validate_symbol(symbol)
                break
            except ValueError as e:
                click.echo(f"  {RED}⚠  {e}{RESET}")

        # Side
        side = click.prompt(
            f"{YELLOW}Side{RESET}",
            type=click.Choice(["BUY", "SELL"], case_sensitive=False),
        ).upper()

        # Order type
        order_type = click.prompt(
            f"{YELLOW}Order type{RESET}",
            type=click.Choice(["MARKET", "LIMIT", "STOP_MARKET"], case_sensitive=False),
        ).upper()

        # Quantity
        while True:
            quantity = click.prompt(f"{YELLOW}Quantity{RESET}").strip()
            try:
                quantity = validate_quantity(quantity)
                break
            except ValueError as e:
                click.echo(f"  {RED}⚠  {e}{RESET}")

        # Price (conditional)
        price = None
        if order_type == "LIMIT":
            while True:
                price = click.prompt(f"{YELLOW}Limit price{RESET}").strip()
                try:
                    price = validate_price(price, order_type)
                    break
                except ValueError as e:
                    click.echo(f"  {RED}⚠  {e}{RESET}")

        # Stop price (conditional)
        stop_price = None
        if order_type == "STOP_MARKET":
            while True:
                stop_price = click.prompt(f"{YELLOW}Stop price{RESET}").strip()
                try:
                    stop_price = validate_stop_price(stop_price, order_type)
                    break
                except ValueError as e:
                    click.echo(f"  {RED}⚠  {e}{RESET}")

        # Confirm
        click.echo()
        click.echo(format_order_request(symbol, side, order_type, quantity, price, stop_price))
        if not click.confirm(f"{YELLOW}Confirm and submit this order?{RESET}", default=True):
            click.echo(f"\n{YELLOW}Order cancelled by user.{RESET}\n")
            return

        _dispatch_order(client, symbol, side, order_type, quantity, price, stop_price)

    except click.Abort:
        click.echo(f"\n{YELLOW}Aborted.{RESET}\n")


# ── account command ───────────────────────────────────────────────────────────

@cli.command("account")
def account():
    """Display account balances and open positions."""
    client = _get_client()
    logger.info("Fetching account info")

    try:
        data = client.get_account()
    except BinanceAPIError as exc:
        click.echo(f"\n{RED}❌  Binance API Error [{exc.code}]: {exc.message}{RESET}\n")
        sys.exit(1)
    except Exception as exc:
        click.echo(f"\n{RED}❌  Error fetching account: {exc}{RESET}\n")
        sys.exit(1)

    click.echo(f"\n{CYAN}{BOLD}=== Account Summary ==={RESET}")
    click.echo(f"  Total Wallet Balance : {data.get('totalWalletBalance', 'N/A')} USDT")
    click.echo(f"  Available Balance    : {data.get('availableBalance', 'N/A')} USDT")
    click.echo(f"  Unrealised PnL       : {data.get('totalUnrealizedProfit', 'N/A')} USDT")

    positions = [p for p in data.get("positions", []) if float(p.get("positionAmt", 0)) != 0]
    if positions:
        click.echo(f"\n  {YELLOW}Open Positions:{RESET}")
        for pos in positions:
            click.echo(
                f"    {pos['symbol']:<12} | Amt: {pos['positionAmt']:<10} "
                f"| Entry: {pos['entryPrice']:<12} | PnL: {pos['unrealizedProfit']}"
            )
    else:
        click.echo(f"  {YELLOW}No open positions.{RESET}")

    click.echo()


# ── Entrypoint ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    cli()
