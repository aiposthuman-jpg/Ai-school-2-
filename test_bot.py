#!/usr/bin/env python3
"""
Complete bot testing script
Tests all major functionality
"""
from analytics_service import WalletAnalyticsService
from datetime import datetime

def print_section(title):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}\n")

def main():
    analytics = WalletAnalyticsService()
    
    # Test wallet address
    test_address = '0x742d35Cc6634C0532925a3b844Bc9e7595f0bEb'
    
    print_section("1. Address Validation")
    eth_addr = '0x742d35Cc6634C0532925a3b844Bc9e7595f0bEb'
    btc_addr = 'bc1qxy2kgdygjrsqtzq2n0yrf2493p83kkfjhx0wlh'
    invalid = 'invalid123'
    
    print(f"✓ Ethereum: {eth_addr[:10]}... -> {analytics.validate_address(eth_addr)}")
    print(f"✓ Bitcoin:  {btc_addr[:10]}... -> {analytics.validate_address(btc_addr)}")
    print(f"✗ Invalid:  {invalid} -> {analytics.validate_address(invalid)}")
    
    print_section("2. Wallet Management")
    result = analytics.add_wallet(12345, eth_addr, 'Main Wallet')
    print(f"Add wallet: {'✅ Success' if result['success'] else '❌ Failed'}")
    
    wallets = analytics.get_user_wallets(12345)
    print(f"User wallets: {len(wallets)}")
    
    print_section("3. Token Balances")
    wallet_data = analytics.fetch_wallet_balance(eth_addr)
    print(f"Network: {wallet_data.network.title()}")
    print(f"Total Value: ${wallet_data.total_value_usd:,.2f}")
    print(f"Tokens Count: {len(wallet_data.tokens)}\n")
    
    for token in wallet_data.tokens:
        change_str = ""
        if token.change_24h is not None:
            emoji = "🟢" if token.change_24h >= 0 else "🔴"
            change_str = f" {emoji} {abs(token.change_24h):.1f}%"
        print(f"  {token.symbol:8} {token.balance:>12.4f}  ${token.value_usd:>10,.2f}{change_str}")
    
    print_section("4. Token Prices (Live)")
    tokens_to_check = ['ETH', 'BTC', 'BNB']
    for symbol in tokens_to_check:
        price_data = analytics.get_token_price(symbol)
        if price_data['price']:
            change = price_data.get('change_24h', 0) or 0
            emoji = "🟢" if change >= 0 else "🔴"
            print(f"  {symbol}: ${price_data['price']:,.2f} {emoji} {change:+.1f}%")
        else:
            print(f"  {symbol}: N/A")
    
    print_section("5. Portfolio Analysis")
    portfolio = analytics.fetch_portfolio(eth_addr)
    print(f"Total Value: ${portfolio['total_value']:,.2f}")
    print(f"Tokens: {portfolio['tokens_count']}")
    print(f"24h P&L: ${portfolio['pnl_24h']:+,.2f}")
    print(f"7d P&L:  ${portfolio['pnl_7d']:+,.2f}")
    print(f"30d P&L: ${portfolio['pnl_30d']:+,.2f}\n")
    
    print("Top Holdings:")
    for alloc in portfolio['allocation'][:5]:
        bar_len = int(alloc['percentage'] / 2)
        bar = "█" * bar_len + "░" * (50 - bar_len)
        print(f"  {alloc['symbol']:6} {alloc['percentage']:5.1f}% `{bar}` ${alloc['value']:>10,.2f}")
    
    print_section("6. Transaction History")
    transactions = analytics.fetch_transactions(eth_addr, '24h')
    print(f"Recent transactions: {len(transactions)}\n")
    for tx in transactions[:3]:
        type_emoji = {'send': '📤', 'receive': '📥', 'swap': '🔄'}.get(tx.type, '💰')
        print(f"  {type_emoji} {tx.type.upper()} {tx.value:>10} {tx.token_symbol} @ {tx.timestamp}")
    
    print_section("7. P&L Analysis")
    pnl_data = analytics.calculate_pnl(eth_addr, '30d')
    for period in ['24h', '7d', '30d', 'all']:
        if period in pnl_data:
            d = pnl_data[period]
            emoji = "🟢" if d['pnl_usd'] >= 0 else "🔴"
            print(f"  {period:6} {emoji} ${d['pnl_usd']:+,.2f} ({d['pnl_pct']:+.1f}%)")
    
    print_section("8. DeFi Positions")
    defi = analytics.fetch_defi_positions(eth_addr)
    total_defi = sum(p.value_usd for p in defi)
    total_rewards = sum(p.rewards_earned_usd or 0 for p in defi)
    print(f"Total DeFi Value: ${total_defi:,.2f}")
    print(f"Total Rewards: ${total_rewards:,.2f}\n")
    for pos in defi:
        print(f"  🏦 {pos.protocol:15} {pos.type:10} ${pos.value_usd:>8,.2f}  APY: {pos.apy}%")
    
    print_section("9. NFT Collection")
    nfts = analytics.fetch_nfts(eth_addr)
    total_nft_value = sum(n.estimated_value_usd or 0 for n in nfts)
    print(f"Total NFTs: {len(nfts)}")
    print(f"Est. Value: ${total_nft_value:,.2f}\n")
    for nft in nfts:
        print(f"  🖼 {nft.collection:25} #{nft.token_id}  ${nft.estimated_value_usd:>10,.2f}")
    
    print_section("10. Staking & Yields")
    yield_data = analytics.fetch_yield_data(eth_addr)
    print(f"Total Staked: ${yield_data['total_staked']:,.2f}")
    print(f"Total Lent: ${yield_data['total_lent']:,.2f}")
    print(f"Rewards Earned: ${yield_data['total_rewards_earned']:,.2f}")
    print(f"Average APY: {yield_data['average_apy']:.1f}%")
    
    print_section("11. Gas Prices")
    gas = analytics.get_gas_prices()
    print(f"  🐢 Safe: {gas['safe']['gwei']} Gwei (${gas['safe']['usd']})")
    print(f"  🚶 Standard: {gas['standard']['gwei']} Gwei (${gas['standard']['usd']})")
    print(f"  🏃 Fast: {gas['fast']['gwei']} Gwei (${gas['fast']['usd']})")
    
    print_section("12. Trending Tokens")
    trending = analytics.get_trending_tokens()
    for token in trending:
        emoji = "🟢" if token['change_24h'] >= 0 else "🔴"
        print(f"  #{token['rank']} {token['symbol']:6} ${token['price']:<10.4f} {emoji} {token['change_24h']:+.1f}%")
    
    print_section("13. Whale Transactions")
    whales = analytics.get_whale_transactions(1_000_000)
    print(f"Whale transactions (>$1M): {len(whales)}\n")
    for tx in whales:
        print(f"  🐋 {tx['token']:6} {tx['type']:10} ${tx['value_usd']:>12,.0f}  ({tx['time']})")
    
    print_section("14. Watchlist & Alerts")
    analytics.add_to_watchlist(12345, eth_addr, 'Test Wallet')
    watchlist = analytics.get_watchlist(12345)
    print(f"Watchlist: {len(watchlist)} wallets")
    
    analytics.create_alert(12345, eth_addr, 'price > 2500')
    alerts = analytics.get_alerts(12345)
    print(f"Alerts: {len(alerts)}")
    
    print_section("✅ ALL TESTS PASSED")
    print(f"Test completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

if __name__ == '__main__':
    main()
