# 💰 Wallet Analytics Telegram Bot

Advanced Telegram bot for wallet analytics with multi-chain support, DeFi tracking, NFTs, and whale monitoring.

## 📊 Balance & Portfolio

| Command | Description |
|---------|-------------|
| `/balance [address]` | All token balances in wallet |
| `/token <symbol> [address]` | Specific token balance |
| `/portfolio [address]` | Detailed portfolio with allocation % |
| `/watchlist` | Your watched wallets list |
| `/add_wallet <address> <name>` | Add wallet for tracking |

## 📈 Analytics

| Command | Description |
|---------|-------------|
| `/history [address] [period]` | Transaction history |
| `/pnl [address]` | Profit/Loss analysis |
| `/nft [address]` | NFT collection overview |
| `/defi [address]` | DeFi protocol positions |
| `/yield [address]` | Staking & farming yields |

## ⚡ Additional Features

| Command | Description |
|---------|-------------|
| `/alerts [address] [condition]` | Price/transaction alerts |
| `/gas` | Current Ethereum gas prices |
| `/price <token>` | Token price & 24h change |
| `/trending` | Top trending tokens today |
| `/whale [min_usd]` | Whale transactions tracking |

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
```

Edit `.env`:
```env
TELEGRAM_BOT_TOKEN=your_bot_token_here
WALLET_ADDRESS=your_default_wallet_address
```

### 3. Run Bot

```bash
python3 bot.py
```

## Features

✅ **Multi-chain Support** - Ethereum, Bitcoin, BSC, Polygon, Arbitrum  
✅ **Real-time Balances** - Token balances with USD values  
✅ **Portfolio Analytics** - Allocation %, P&L tracking  
✅ **DeFi Integration** - Aave, Uniswap, Lido positions  
✅ **NFT Tracking** - Collection overview with floor prices  
✅ **Transaction History** - Full tx history with filtering  
✅ **Gas Prices** - Real-time ETH gas tracking  
✅ **Whale Alerts** - Monitor large transactions  
✅ **Price Alerts** - Custom notifications  
✅ **Watchlist** - Track multiple wallets  

## Interactive Menu

The bot provides an interactive keyboard with buttons:
- 📊 Balance - View all token balances
- 💼 Portfolio - Detailed portfolio analysis
- 📈 History - Transaction history
- 💰 P&L - Profit/Loss breakdown
- 🖼 NFT - NFT collection
- 🏦 DeFi - DeFi positions
- 🎯 Yield - Staking & farming
- ⛽ Gas - Current gas prices
- 👀 Watchlist - Watched wallets
- 🐋 Whales - Large transactions
- 🔔 Alerts - Price alerts
- 📊 Trending - Trending tokens
- 👛 My Wallets - Manage wallets

## Project Structure

```
Ai-school-2-/
├── bot.py                  # Main bot application
├── analytics_service.py    # Wallet analytics service
├── wallet_service.py       # Legacy wallet service
├── test_cli.py            # CLI test interface
├── requirements.txt       # Python dependencies
├── .env.example          # Environment variables template
└── README.md             # This file
```

## API Integration

The bot is designed to integrate with:
- **CoinGecko API** - Token prices
- **Etherscan API** - Ethereum blockchain data
- **Moralis API** - Multi-chain wallet data
- **Blockchain.info** - Bitcoin data

## Customization

To connect real data sources, update `analytics_service.py`:

```python
# Add your API keys
self.etherscan_api_key = 'YOUR_KEY'
self.moralis_api_key = 'YOUR_KEY'

# Replace demo data with real API calls
def fetch_wallet_balance(self, address: str):
    # Use Etherscan/Moralis API
    response = requests.get(f'https://api.etherscan.io/api?module=account&action=balance&address={address}')
```

## Troubleshooting

**Bot doesn't respond:**
- Check `TELEGRAM_BOT_TOKEN` in `.env`
- Ensure bot is running: `ps aux | grep bot.py`
- Check logs for errors

**No data showing:**
- Bot uses demo data by default
- Configure real APIs in `analytics_service.py`

## Dependencies

- `python-telegram-bot` - Telegram Bot API
- `requests` - HTTP library
- `python-dotenv` - Environment variables

## License

MIT
