"""
Test CLI interface for wallet bot - run locally without Telegram token.
"""
from wallet_service import WalletService
from datetime import datetime


def print_separator():
    print("\n" + "=" * 60 + "\n")


def print_coin_details(coin):
    """Print detailed coin information."""
    print(f"💰 {coin.name} ({coin.symbol})")
    print(f"   ├─ Total:     {coin.total_balance} {coin.symbol}")
    print(f"   ├─ Used:      {coin.used_amount} {coin.symbol}")
    print(f"   └─ Available: {coin.available_amount} {coin.symbol}")
    
    if coin.price_usd:
        available_value = coin.available_amount * coin.price_usd
        used_value = coin.used_amount * coin.price_usd
        total_value = coin.total_balance * coin.price_usd
        print(f"\n   💵 Available Value: ${available_value:,.2f}")
        print(f"   💵 Used Value:      ${used_value:,.2f}")
        print(f"   💵 Total Value:     ${total_value:,.2f}")
    
    if coin.last_updated:
        print(f"\n   🕒 Updated: {coin.last_updated}")
    print()


def show_portfolio(wallet_service):
    """Display complete portfolio summary."""
    summary = wallet_service.get_portfolio_summary()
    coins = wallet_service.get_all_coins()
    
    print_separator()
    print("📊 PORTFOLIO SUMMARY")
    print_separator()
    print(f"   👛 Wallet: {summary['wallet_address'][:10]}...{summary['wallet_address'][-8:]}")
    print(f"   📦 Total Coins: {summary['total_coins']}")
    print(f"   💵 Available Value: ${summary['total_value_usd']:,.2f}")
    print(f"   📉 Used Value:      ${summary['total_used_usd']:,.2f}")
    print(f"   💎 Total Portfolio:  ${summary['total_value_usd'] + summary['total_used_usd']:,.2f}")
    print_separator()
    
    print("💰 ALL COINS IN WALLET\n")
    print(f"   {'Symbol':<10} {'Available':>12} {'Used':>12} {'Total':>12}")
    print("   " + "-" * 50)
    
    for coin in coins:
        print(f"   {coin.symbol:<10} {coin.available_amount:>12.4f} {coin.used_amount:>12.4f} {coin.total_balance:>12.4f}")
    
    print()


def show_coin_detail(wallet_service, symbol):
    """Display specific coin details."""
    coin = wallet_service.get_coin_by_symbol(symbol.upper())
    
    if not coin:
        print(f"\n❌ Coin {symbol.upper()} not found in wallet.\n")
        return
    
    print_separator()
    print_coin_details(coin)


def main():
    """Main CLI loop."""
    wallet_address = "0x742d35Cc6634C0532925a3b844Bc9e7595f0bEb"
    wallet_service = WalletService(wallet_address)
    
    print("\n" + "=" * 60)
    print("💰 WALLET COIN TRACKER - TEST MODE")
    print("=" * 60)
    print("\nAvailable commands:")
    print("   portfolio  - View complete portfolio summary")
    print("   coins      - List all coins")
    print("   balance <SYMBOL> - Check specific coin (e.g., balance ETH)")
    print("   help       - Show commands")
    print("   exit       - Exit")
    print_separator()
    
    # Show portfolio by default on start
    show_portfolio(wallet_service)
    
    while True:
        try:
            user_input = input("Enter command> ").strip()
            
            if not user_input:
                continue
            
            parts = user_input.split()
            command = parts[0].lower()
            
            if command in ['exit', 'quit', 'q']:
                print("\n👋 Goodbye!\n")
                break
            
            elif command in ['help', 'h']:
                print("\n📖 Available Commands:")
                print("   portfolio          - View complete portfolio summary")
                print("   coins              - List all coins with balances")
                print("   balance <SYMBOL>   - Check specific coin details")
                print("   help               - Show this help message")
                print("   exit               - Exit the program\n")
            
            elif command == 'portfolio':
                show_portfolio(wallet_service)
            
            elif command in ['coins', 'list']:
                print("\n💰 ALL COINS IN WALLET\n")
                coins = wallet_service.get_all_coins()
                for i, coin in enumerate(coins, 1):
                    print(f"   {i}. {coin.name} ({coin.symbol})")
                    print(f"      Available: {coin.available_amount} | Used: {coin.used_amount} | Total: {coin.total_balance}")
                    if coin.price_usd:
                        value = coin.available_amount * coin.price_usd
                        print(f"      Value: ${value:,.2f}")
                    print()
            
            elif command in ['balance', 'bal', 'b']:
                if len(parts) < 2:
                    print("\n⚠️  Usage: balance <SYMBOL>")
                    print("   Example: balance ETH\n")
                    continue
                
                symbol = parts[1]
                show_coin_detail(wallet_service, symbol)
            
            else:
                print(f"\n❌ Unknown command: {command}")
                print("   Type 'help' for available commands\n")
        
        except KeyboardInterrupt:
            print("\n\n👋 Goodbye!\n")
            break
        except EOFError:
            print("\n\n👋 Goodbye!\n")
            break


if __name__ == '__main__':
    main()
