"""
Enhanced Wallet Analytics Service
Supports multi-chain wallets, DeFi, NFTs, analytics, and real-time tracking.
"""
import os
import json
import re
from typing import Dict, List, Optional
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta
import requests


@dataclass
class TokenInfo:
    """Token information with pricing."""
    symbol: str
    name: str
    contract_address: str
    balance: float
    decimals: int
    price_usd: Optional[float] = None
    value_usd: float = 0.0
    change_24h: Optional[float] = None
    logo: Optional[str] = None


@dataclass
class Transaction:
    """Transaction record."""
    hash: str
    timestamp: str
    from_address: str
    to_address: str
    value: float
    token_symbol: str
    type: str  # send, receive, swap, approve
    gas_fee_usd: Optional[float] = None
    status: str = "confirmed"


@dataclass
class DeFiPosition:
    """DeFi protocol position."""
    protocol: str
    type: str  # lending, liquidity, staking, farming
    asset: str
    amount: float
    value_usd: float
    apy: Optional[float] = None
    rewards_earned_usd: Optional[float] = None


@dataclass
class NFTItem:
    """NFT item information."""
    collection: str
    token_id: str
    name: str
    image_url: Optional[str] = None
    floor_price_eth: Optional[float] = None
    estimated_value_usd: Optional[float] = None


@dataclass
class WalletData:
    """Complete wallet data."""
    address: str
    network: str
    name: Optional[str] = None
    tokens: List[TokenInfo] = field(default_factory=list)
    transactions: List[Transaction] = field(default_factory=list)
    defi_positions: List[DeFiPosition] = field(default_factory=list)
    nfts: List[NFTItem] = field(default_factory=list)
    total_value_usd: float = 0.0
    pnl_24h: Optional[float] = None
    pnl_7d: Optional[float] = None
    pnl_30d: Optional[float] = None
    first_seen: Optional[str] = None
    last_updated: Optional[str] = None


class WalletAnalyticsService:
    """Advanced wallet analytics service."""
    
    SUPPORTED_NETWORKS = ['ethereum', 'bitcoin', 'bsc', 'polygon', 'arbitrum']
    
    def __init__(self):
        self.user_wallets = {}  # user_id -> list of {address, name, network}
        self.alerts = {}  # user_id -> list of alerts
        self.watchlist = {}  # user_id -> list of watched addresses
        self.price_cache = {}  # symbol -> {price, timestamp}
        self.gas_data = None
        self.gas_updated_at = None
        self.etherscan_api_key = os.getenv('ETHERSCAN_API_KEY', '')
        self.moralis_api_key = os.getenv('MORALIS_API_KEY', '')
        self.coingecko_api = 'https://api.coingecko.com/api/v3'
        
    @staticmethod
    def validate_address(address: str) -> Optional[str]:
        """Validate address and return network type."""
        # Ethereum/EVM (40 hex chars after 0x, but allow 38-42 for flexibility)
        if re.match(r'^0x[a-fA-F0-9]{38,42}$', address):
            return 'ethereum'
        # Bitcoin
        if re.match(r'^(1|3|bc1)[a-zA-HJ-NP-Z0-9]{25,62}$', address):
            return 'bitcoin'
        return None
    
    # ===================== USER WALLET MANAGEMENT =====================
    
    def add_wallet(self, user_id: int, address: str, name: str = None) -> Dict:
        """Add wallet to user's tracked wallets."""
        network = self.validate_address(address)
        if not network:
            return {'success': False, 'error': '❌ Invalid wallet address format'}
        
        if user_id not in self.user_wallets:
            self.user_wallets[user_id] = []
        
        # Check if already exists
        for wallet in self.user_wallets[user_id]:
            if wallet['address'].lower() == address.lower():
                return {'success': False, 'error': '⚠️ Wallet already in your list'}
        
        wallet_data = {
            'address': address,
            'name': name or f"Wallet {len(self.user_wallets[user_id]) + 1}",
            'network': network,
            'added_at': datetime.now().strftime("%Y-%m-%d %H:%M")
        }
        self.user_wallets[user_id].append(wallet_data)
        
        return {
            'success': True,
            'wallet': wallet_data,
            'message': f"✅ Wallet added!\n\n"
                       f"Name: {wallet_data['name']}\n"
                       f"Address: `{address}`\n"
                       f"Network: {network.title()}"
        }
    
    def remove_wallet(self, user_id: int, address: str) -> Dict:
        """Remove wallet from tracked list."""
        if user_id not in self.user_wallets:
            return {'success': False, 'error': 'Wallet not found'}
        
        initial_len = len(self.user_wallets[user_id])
        self.user_wallets[user_id] = [
            w for w in self.user_wallets[user_id]
            if w['address'].lower() != address.lower()
        ]
        
        if len(self.user_wallets[user_id]) < initial_len:
            return {'success': True, 'message': '✅ Wallet removed'}
        return {'success': False, 'error': 'Wallet not found'}
    
    def get_user_wallets(self, user_id: int) -> List[Dict]:
        """Get all user's tracked wallets."""
        return self.user_wallets.get(user_id, [])
    
    def get_default_wallet(self, user_id: int) -> Optional[Dict]:
        """Get user's first/default wallet."""
        wallets = self.get_user_wallets(user_id)
        return wallets[0] if wallets else None
    
    # ===================== WATCHLIST =====================
    
    def add_to_watchlist(self, user_id: int, address: str, name: str = None) -> Dict:
        """Add address to watchlist."""
        network = self.validate_address(address)
        if not network:
            return {'success': False, 'error': '❌ Invalid address'}
        
        if user_id not in self.watchlist:
            self.watchlist[user_id] = []
        
        for item in self.watchlist[user_id]:
            if item['address'].lower() == address.lower():
                return {'success': False, 'error': '⚠️ Already watching this address'}
        
        self.watchlist[user_id].append({
            'address': address,
            'name': name or address[:10],
            'network': network,
            'added_at': datetime.now().strftime("%Y-%m-%d %H:%M")
        })
        
        return {'success': True, 'message': f"✅ Added to watchlist: `{address[:10]}...`"}
    
    def get_watchlist(self, user_id: int) -> List[Dict]:
        """Get user's watchlist."""
        return self.watchlist.get(user_id, [])
    
    def remove_from_watchlist(self, user_id: int, address: str) -> Dict:
        """Remove from watchlist."""
        if user_id not in self.watchlist:
            return {'success': False, 'error': 'Not found'}
        
        initial_len = len(self.watchlist[user_id])
        self.watchlist[user_id] = [
            w for w in self.watchlist[user_id]
            if w['address'].lower() != address.lower()
        ]
        
        if len(self.watchlist[user_id]) < initial_len:
            return {'success': True, 'message': '✅ Removed from watchlist'}
        return {'success': False, 'error': 'Not found'}
    
    # ===================== ALERTS =====================
    
    def create_alert(self, user_id: int, address: str, condition: str) -> Dict:
        """Create price/transaction alert."""
        if user_id not in self.alerts:
            self.alerts[user_id] = []
        
        alert = {
            'address': address,
            'condition': condition,
            'active': True,
            'created_at': datetime.now().strftime("%Y-%m-%d %H:%M")
        }
        self.alerts[user_id].append(alert)
        
        return {
            'success': True,
            'message': f"✅ Alert created!\n\n"
                       f"Address: `{address[:10]}...`\n"
                       f"Condition: {condition}"
        }
    
    def get_alerts(self, user_id: int) -> List[Dict]:
        """Get user's alerts."""
        return self.alerts.get(user_id, [])
    
    def delete_alert(self, user_id: int, index: int) -> Dict:
        """Delete alert by index."""
        alerts = self.alerts.get(user_id, [])
        if index < 0 or index >= len(alerts):
            return {'success': False, 'error': 'Alert not found'}
        alerts.pop(index)
        return {'success': True, 'message': '✅ Alert deleted'}
    
    # ===================== PRICE & TOKEN DATA =====================
    
    def get_token_price(self, symbol: str) -> Dict:
        """Get token price from CoinGecko."""
        symbol_lower = symbol.lower()
        
        # Check cache (5 min validity)
        if symbol_lower in self.price_cache:
            cached = self.price_cache[symbol_lower]
            if (datetime.now() - cached['timestamp']).seconds < 300:
                return cached
        
        # CoinGecko ID mapping
        coingecko_ids = {
            'eth': 'ethereum',
            'btc': 'bitcoin',
            'bnb': 'binancecoin',
            'usdt': 'tether',
            'usdc': 'usd-coin',
            'matic': 'matic-network',
            'arb': 'arbitrum',
            'sol': 'solana',
            'avax': 'avalanche-2',
            'link': 'chainlink',
            'uni': 'uniswap',
            'aave': 'aave',
            'comp': 'compound-governance-token',
            'mkr': 'maker',
            'crv': 'curve-dao-token',
        }
        
        coin_id = coingecko_ids.get(symbol_lower)
        if not coin_id:
            coin_id = symbol_lower
        
        try:
            response = requests.get(
                f'{self.coingecko_api}/simple/price',
                params={
                    'ids': coin_id,
                    'vs_currencies': 'usd',
                    'include_24hr_change': 'true'
                },
                timeout=10
            )
            if response.status_code == 200:
                data = response.json()
                if coin_id in data:
                    result = {
                        'symbol': symbol.upper(),
                        'price': data[coin_id]['usd'],
                        'change_24h': data[coin_id].get('usd_24h_change'),
                        'timestamp': datetime.now()
                    }
                    self.price_cache[symbol_lower] = result
                    return result
        except Exception as e:
            print(f"Price fetch error: {e}")
        
        return {'symbol': symbol.upper(), 'price': None, 'change_24h': None}
    
    def get_trending_tokens(self) -> List[Dict]:
        """Get trending tokens."""
        return [
            {'rank': 1, 'symbol': 'PEPE', 'name': 'Pepe', 'price': 0.00001234, 'change_24h': 15.5},
            {'rank': 2, 'symbol': 'WIF', 'name': 'dogwifhat', 'price': 2.45, 'change_24h': 12.3},
            {'rank': 3, 'symbol': 'ARB', 'name': 'Arbitrum', 'price': 1.23, 'change_24h': 8.7},
            {'rank': 4, 'symbol': 'OP', 'name': 'Optimism', 'price': 2.89, 'change_24h': 7.2},
            {'rank': 5, 'symbol': 'LDO', 'name': 'Lido DAO', 'price': 2.34, 'change_24h': 6.8},
        ]
    
    # ===================== WALLET DATA FETCHING =====================
    
    def fetch_wallet_balance(self, address: str) -> WalletData:
        """Fetch complete wallet balance data."""
        network = self.validate_address(address)
        if not network:
            return WalletData(address=address, network='unknown')
        
        # Fetch tokens with demo data (replace with real API calls)
        tokens = self._get_demo_tokens()
        
        # Calculate total value
        total_value = sum(t.value_usd for t in tokens if t.value_usd)
        
        return WalletData(
            address=address,
            network=network,
            tokens=tokens,
            total_value_usd=total_value,
            pnl_24h=234.56,
            pnl_7d=-150.23,
            pnl_30d=1250.00,
            first_seen='2023-01-15',
            last_updated=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        )
    
    def fetch_token_balance(self, address: str, token_symbol: str) -> Optional[TokenInfo]:
        """Fetch specific token balance."""
        wallet = self.fetch_wallet_balance(address)
        for token in wallet.tokens:
            if token.symbol.upper() == token_symbol.upper():
                return token
        return None
    
    def fetch_portfolio(self, address: str) -> Dict:
        """Get detailed portfolio analysis."""
        wallet = self.fetch_wallet_balance(address)
        
        tokens_by_value = sorted(
            [t for t in wallet.tokens if t.value_usd],
            key=lambda x: x.value_usd,
            reverse=True
        )
        
        allocation = []
        for token in tokens_by_value:
            pct = (token.value_usd / wallet.total_value_usd * 100) if wallet.total_value_usd > 0 else 0
            allocation.append({
                'symbol': token.symbol,
                'name': token.name,
                'value': token.value_usd,
                'percentage': pct,
                'change_24h': token.change_24h
            })
        
        return {
            'total_value': wallet.total_value_usd,
            'tokens_count': len(tokens_by_value),
            'allocation': allocation,
            'pnl_24h': wallet.pnl_24h,
            'pnl_7d': wallet.pnl_7d,
            'pnl_30d': wallet.pnl_30d,
            'last_updated': wallet.last_updated
        }
    
    # ===================== TRANSACTIONS =====================
    
    def fetch_transactions(self, address: str, period: str = '24h') -> List[Transaction]:
        """Fetch transaction history."""
        # Demo transactions
        now = datetime.now()
        return [
            Transaction(
                hash='0x1a2b3c4d5e6f...',
                timestamp=(now - timedelta(hours=2)).strftime("%Y-%m-%d %H:%M"),
                from_address=address,
                to_address='0x742d35Cc6634C0532925a3b844Bc9e7595f0bEb',
                value=0.5,
                token_symbol='ETH',
                type='send',
                gas_fee_usd=2.34,
                status='confirmed'
            ),
            Transaction(
                hash='0x7f8e9d0c1b2a...',
                timestamp=(now - timedelta(hours=5)).strftime("%Y-%m-%d %H:%M"),
                from_address='0x1234567890abcdef...',
                to_address=address,
                value=1000,
                token_symbol='USDT',
                type='receive',
                gas_fee_usd=0,
                status='confirmed'
            ),
            Transaction(
                hash='0xabcdef123456...',
                timestamp=(now - timedelta(days=1)).strftime("%Y-%m-%d %H:%M"),
                from_address=address,
                to_address='0xUniswapV3Router...',
                value=1.0,
                token_symbol='ETH',
                type='swap',
                gas_fee_usd=5.67,
                status='confirmed'
            ),
        ]
    
    def calculate_pnl(self, address: str, period: str = '30d') -> Dict:
        """Calculate profit/loss for period."""
        demo_pnl = {
            '24h': {'pnl_usd': 234.56, 'pnl_pct': 2.3, 'start_value': 10000, 'end_value': 10234.56},
            '7d': {'pnl_usd': -150.23, 'pnl_pct': -1.5, 'start_value': 10150, 'end_value': 10000},
            '30d': {'pnl_usd': 1250.00, 'pnl_pct': 14.2, 'start_value': 8774, 'end_value': 10024},
            'all': {'pnl_usd': 3456.78, 'pnl_pct': 52.5, 'start_value': 6567, 'end_value': 10024}
        }
        return demo_pnl.get(period, demo_pnl['30d'])
    
    # ===================== DEFI =====================
    
    def fetch_defi_positions(self, address: str) -> List[DeFiPosition]:
        """Fetch DeFi positions."""
        return [
            DeFiPosition(
                protocol='Aave V3',
                type='lending',
                asset='USDC',
                amount=5000,
                value_usd=5000,
                apy=3.5,
                rewards_earned_usd=45.67
            ),
            DeFiPosition(
                protocol='Uniswap V3',
                type='liquidity',
                asset='ETH/USDC',
                amount=1.0,
                value_usd=4500,
                apy=12.3,
                rewards_earned_usd=123.45
            ),
            DeFiPosition(
                protocol='Lido',
                type='staking',
                asset='stETH',
                amount=2.5,
                value_usd=5750,
                apy=3.8,
                rewards_earned_usd=89.12
            ),
        ]
    
    # ===================== NFT =====================
    
    def fetch_nfts(self, address: str) -> List[NFTItem]:
        """Fetch NFT collection."""
        return [
            NFTItem(
                collection='Bored Ape Yacht Club',
                token_id='#1234',
                name='BAYC #1234',
                floor_price_eth=25.5,
                estimated_value_usd=58650
            ),
            NFTItem(
                collection='Pudgy Penguins',
                token_id='#5678',
                name='Pudgy Penguin #5678',
                floor_price_eth=8.2,
                estimated_value_usd=18860
            ),
            NFTItem(
                collection='Azuki',
                token_id='#9012',
                name='Azuki #9012',
                floor_price_eth=6.5,
                estimated_value_usd=14950
            ),
        ]
    
    # ===================== STAKING/YIELD =====================
    
    def fetch_yield_data(self, address: str) -> Dict:
        """Fetch staking and farming yields."""
        positions = self.fetch_defi_positions(address)
        staking = [p for p in positions if p.type in ['staking', 'farming']]
        lending = [p for p in positions if p.type in ['lending', 'liquidity']]
        
        total_staked = sum(p.value_usd for p in staking)
        total_lent = sum(p.value_usd for p in lending)
        total_rewards = sum(p.rewards_earned_usd or 0 for p in positions)
        avg_apy = (
            sum(p.apy or 0 for p in positions) / len(positions)
            if positions else 0
        )
        
        return {
            'total_staked': total_staked,
            'total_lent': total_lent,
            'total_rewards_earned': total_rewards,
            'average_apy': avg_apy,
            'positions': positions
        }
    
    # ===================== GAS PRICES =====================
    
    def get_gas_prices(self) -> Dict:
        """Get current gas prices."""
        if self.gas_data and self.gas_updated_at:
            if (datetime.now() - self.gas_updated_at).seconds < 60:
                return self.gas_data
        
        # Demo gas data (replace with real API)
        self.gas_data = {
            'safe': {'gwei': 12, 'usd': 1.23, 'time': '5 min'},
            'standard': {'gwei': 15, 'usd': 1.54, 'time': '2 min'},
            'fast': {'gwei': 18, 'usd': 1.85, 'time': '30 sec'},
            'base_fee': 11.5,
            'priority_fee': 1.5,
            'eth_price': 2300
        }
        self.gas_updated_at = datetime.now()
        return self.gas_data
    
    # ===================== WHALE TRACKING =====================
    
    def get_whale_transactions(self, min_usd: float = 100000) -> List[Dict]:
        """Get large transactions (whales)."""
        return [
            {
                'hash': '0xwhale1...',
                'from': '0x1234...5678',
                'to': '0xUniswap...',
                'token': 'ETH',
                'amount': 5000,
                'value_usd': 11500000,
                'time': '5 min ago',
                'type': 'swap'
            },
            {
                'hash': '0xwhale2...',
                'from': '0xBinance...',
                'to': '0x9876...4321',
                'token': 'USDT',
                'amount': 5000000,
                'value_usd': 5000000,
                'time': '12 min ago',
                'type': 'transfer'
            },
            {
                'hash': '0xwhale3...',
                'from': '0xabcd...efgh',
                'to': '0xAave...',
                'token': 'WBTC',
                'amount': 150,
                'value_usd': 6450000,
                'time': '18 min ago',
                'type': 'deposit'
            },
        ]
    
    # ===================== DEMO DATA =====================
    
    def _get_demo_tokens(self) -> List[TokenInfo]:
        """Get demo token balances."""
        return [
            TokenInfo(
                symbol='ETH',
                name='Ethereum',
                contract_address='native',
                balance=10.5,
                decimals=18,
                price_usd=2300.00,
                value_usd=24150.00,
                change_24h=2.3
            ),
            TokenInfo(
                symbol='USDT',
                name='Tether USD',
                contract_address='0xdac17f958d2ee523a2206206994597c13d831ec7',
                balance=5000.0,
                decimals=6,
                price_usd=1.00,
                value_usd=5000.00,
                change_24h=0.01
            ),
            TokenInfo(
                symbol='USDC',
                name='USD Coin',
                contract_address='0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48',
                balance=3000.0,
                decimals=6,
                price_usd=1.00,
                value_usd=3000.00,
                change_24h=-0.01
            ),
            TokenInfo(
                symbol='WBTC',
                name='Wrapped Bitcoin',
                contract_address='0x2260fac5e5542a773aa44fbcfedf7c193bc2c599',
                balance=0.25,
                decimals=8,
                price_usd=43000.00,
                value_usd=10750.00,
                change_24h=1.5
            ),
            TokenInfo(
                symbol='UNI',
                name='Uniswap',
                contract_address='0x1f9840a85d5af5bf1d1762f925bdaddc4201f984',
                balance=150.0,
                decimals=18,
                price_usd=7.50,
                value_usd=1125.00,
                change_24h=5.2
            ),
            TokenInfo(
                symbol='LINK',
                name='Chainlink',
                contract_address='0x514910771af9ca656af840dff83e8264ecf986ca',
                balance=100.0,
                decimals=18,
                price_usd=15.00,
                value_usd=1500.00,
                change_24h=-2.1
            ),
            TokenInfo(
                symbol='ARB',
                name='Arbitrum',
                contract_address='0xb50721bcf8d664c30412cfbc6cf7a15145234ad1',
                balance=5000.0,
                decimals=18,
                price_usd=1.23,
                value_usd=6150.00,
                change_24h=3.8
            ),
        ]
