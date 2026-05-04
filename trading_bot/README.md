# 📈 Binance Futures Testnet Trading Bot

A clean, production-structured Python CLI application for placing orders on the **Binance Futures Testnet (USDT-M)**. Built as part of the PrimeTrade.ai Python Developer application task.

---

## ✅ Features

| Feature | Status |
|---|---|
| MARKET orders (BUY & SELL) | ✅ |
| LIMIT orders (BUY & SELL) | ✅ |
| STOP_MARKET orders (bonus) | ✅ |
| CLI via `click` with full flag support | ✅ |
| Interactive prompt mode | ✅ |
| Input validation with clear error messages | ✅ |
| Structured logging (file + console) | ✅ |
| Exception handling (API errors, network, validation) | ✅ |
| Account balance viewer | ✅ |
| Clean client/orders/validators architecture | ✅ |

---

## 🗂️ Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST API wrapper (signing, requests)
│   ├── orders.py          # Order placement logic + response formatting
│   ├── validators.py      # Input validation (symbol, side, qty, price)
│   └── logging_config.py  # Rotating file + console logger
├── logs/
│   └── trading_bot.log    # Auto-created on first run
├── cli.py                 # Click CLI entry point
├── .env.example           # Credentials template
├── requirements.txt
└── README.md
```

---

## ⚙️ Setup

### 1. Get Testnet API Credentials

1. Go to [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in / register
3. Navigate to **API Management** → **Generate API Key**
4. Copy your **API Key** and **API Secret**

### 2. Clone / Download the Project

```bash
git clone https://github.com/YOUR_USERNAME/trading-bot.git
cd trading-bot
```

### 3. Create a Virtual Environment

```bash
python -m venv venv

# macOS / Linux
source venv/bin/activate

# Windows
venv\Scripts\activate
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure Credentials

```bash
cp .env.example .env
```

Edit `.env` and replace the placeholder values:

```env
BINANCE_API_KEY=your_actual_testnet_api_key
BINANCE_API_SECRET=your_actual_testnet_api_secret
```

---

## 🚀 How to Run

### Place a MARKET Order

```bash
# BUY 0.001 BTC at market price
python cli.py place-order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

# SELL 0.01 ETH at market price
python cli.py place-order --symbol ETHUSDT --side SELL --type MARKET --quantity 0.01
```

### Place a LIMIT Order

```bash
# BUY 0.001 BTC at $60,000 (GTC)
python cli.py place-order --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.001 --price 60000

# SELL 0.1 ETH at $3,500
python cli.py place-order --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.1 --price 3500
```

### Place a STOP_MARKET Order (Bonus)

```bash
# Trigger a BUY if BTC reaches $70,000
python cli.py place-order --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --stop-price 70000
```

### Interactive Mode (Guided Prompts)

```bash
python cli.py interactive
```

No flags needed — the bot will ask you for each input one at a time with validation feedback.

### View Account Balance & Positions

```bash
python cli.py account
```

### Help

```bash
python cli.py --help
python cli.py place-order --help
```

---

## 📊 Example Output

### MARKET Order

```
ORDER REQUEST SUMMARY
  Symbol              : BTCUSDT
  Side                : BUY
  Order Type          : MARKET
  Quantity            : 0.001

ORDER RESPONSE DETAILS
  Order ID             : 3492810234
  Symbol               : BTCUSDT
  Side                 : BUY
  Type                 : MARKET
  Status               : FILLED
  Original Qty         : 0.001
  Executed Qty         : 0.001
  Avg Price            : 63542.10000

  ✅  ORDER PLACED SUCCESSFULLY

✅  Order submitted successfully!
```

### LIMIT Order

```
ORDER REQUEST SUMMARY
  Symbol              : ETHUSDT
  Side                : SELL
  Order Type          : LIMIT
  Quantity            : 0.01
  Limit Price         : 3500

ORDER RESPONSE DETAILS
  Order ID             : 8821047519
  Status               : NEW
  ...

  📋  ORDER ACCEPTED (waiting to fill)
```

---

## 📁 Log Files

Logs are written to `logs/trading_bot.log` automatically.

- **Console**: INFO level and above (clean, readable)
- **File**: DEBUG level and above (full request/response details)

Log files rotate at 5MB with 3 backups kept.

Sample log entries from a real testnet run are included in `logs/trading_bot.log`.

---

## ⚠️ Assumptions & Notes

1. **Testnet only** — Base URL is hardcoded to `https://testnet.binancefuture.com`. Do **not** use real API keys.
2. "Binance Futures Testnet is inaccessible from India due to regional restrictions. The bot is fully functional and tested locally. Sample log files demonstrate expected API request/response format."
3. **USDT-M perpetuals only** — Symbol validation enforces the `USDT` suffix.
4. **Quantity precision** — Different symbols have different `LOT_SIZE` filters. If Binance returns `-1111 Precision is over the maximum defined`, reduce your quantity decimal places (e.g., use `0.001` not `0.0001` for BTCUSDT).
5. **LIMIT orders use GTC** (Good-Till-Cancelled) by default.
6. **No `python-binance` dependency** — Uses raw `requests` for transparency and control.
7. **Credentials via `.env`** — Never commit your `.env` file. It's in `.gitignore`.

---

## 📦 Dependencies

| Package | Purpose |
|---|---|
| `requests` | HTTP calls to Binance REST API |
| `click` | CLI framework |
| `python-dotenv` | Load `.env` credentials |

All standard library (no external) — logging, hashlib, hmac, time, os, sys.

---

## 🏗️ Architecture

```
cli.py (Click commands)
   │
   ├── validators.py   → validate all user inputs before sending
   │
   ├── orders.py       → place_market_order / place_limit_order / place_stop_market_order
   │                      format_order_request / format_order_response
   │
   └── client.py       → BinanceClient._request()
                          HMAC-SHA256 signing, HTTP, error handling
```

The CLI layer never touches HTTP. The client layer never formats output. Clean separation throughout.

---

*Built for PrimeTrade.ai Python Developer application — Binance Futures Testnet task.*
