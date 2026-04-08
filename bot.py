"""
Multi-chain Wallet Bot
Shows real balances for ETH, BTC, SOL, ATOM on any wallet address
"""
import os
import logging
from dotenv import load_dotenv
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
    MessageHandler,
    filters,
)
from multichain_service import MultiChainWalletService

# Logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

load_dotenv()

wallet_service = None


def get_user_id(update: Update) -> int:
    if update.message:
        return update.message.from_user.id
    elif update.callback_query:
        return update.callback_query.from_user.id
    return 0


def format_usd(value: float) -> str:
    if value is None or value == 0:
        return "$0.00"
    if abs(value) >= 1_000_000:
        return f"${value/1_000_000:,.2f}M"
    if abs(value) >= 1_000:
        return f"${value/1_000:,.2f}"
    return f"${value:,.2f}"


def get_main_keyboard() -> InlineKeyboardMarkup:
    keyboard = [
        [
            InlineKeyboardButton("💰 Мій Баланс", callback_data='my_balance'),
            InlineKeyboardButton("🔍 Пошук Адреси", callback_data='search_address'),
        ],
        [
            InlineKeyboardButton("👛 Мої Гаманці", callback_data='my_wallets'),
            InlineKeyboardButton("📊 Курси Монет", callback_data='prices'),
        ],
        [
            InlineKeyboardButton("❓ Допомога", callback_data='help'),
        ]
    ]
    return InlineKeyboardMarkup(keyboard)


def get_back_keyboard() -> InlineKeyboardMarkup:
    keyboard = [[InlineKeyboardButton("🔙 Головне меню", callback_data='main_menu')]]
    return InlineKeyboardMarkup(keyboard)


# ===================== COMMANDS =====================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Start command."""
    user_id = get_user_id(update)
    wallets = wallet_service.get_wallets(user_id)
    
    wallet_info = ""
    if wallets:
        wallet_info = f"\n\n👛 *У вас {len(wallets)} гаманець(ів):*"
        for w in wallets[:3]:
            addr = w['address']
            short = f"{addr[:8]}...{addr[-6:]}" if len(addr) > 20 else addr
            wallet_info += f"\n• {short} ({w['network'].title()})"
    
    message = (
        f"💰 *Multi-Chain Wallet Bot*\n\n"
        f"Перевіряйте баланси ETH, BTC, SOL, ATOM\n\n"
        f"🌐 *Підтримувані мережі:*\n"
        f"• Ethereum (ETH)\n"
        f"• Bitcoin (BTC)\n"
        f"• Solana (SOL)\n"
        f"• Cosmos (ATOM)"
        f"{wallet_info}\n\n"
        f"💡 Просто надішліть адресу гаманця або оберіть дію:"
    )
    
    await update.message.reply_text(
        message,
        parse_mode='Markdown',
        reply_markup=get_main_keyboard()
    )


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Help command."""
    message = (
        "📖 *Як користуватись*\n\n"
        
        "*1️⃣ Додати гаманець:*\n"
        f"Просто надішліть адресу:\n"
        f"• Ethereum: `0x742d35Cc...`\n"
        f"• Bitcoin: `bc1qxy2k...` або `1A1zP1...`\n"
        f"• Solana: `HN7cAB...`\n"
        f"• Cosmos: `cosmos1...`\n\n"
        
        "*2️⃣ Переглянути баланс:*\n"
        f"• `/balance` - ваш основний гаманець\n"
        f"• `/balance <address>` - будь-який гаманець\n\n"
        
        "*3️⃣ Курси монет:*\n"
        f"• `/prices` - поточні курси ETH, BTC, SOL, ATOM\n"
        f"• `/price ETH` - курс конкретної монети\n\n"
        
        "*4️⃣ Управління:*\n"
        f"• `/wallets` - ваші гаманці\n"
        f"• `/remove <address>` - видалити гаманець"
    )
    
    if update.message:
        await update.message.reply_text(message, parse_mode='Markdown', reply_markup=get_main_keyboard())
    else:
        await update.callback_query.edit_message_text(message, parse_mode='Markdown', reply_markup=get_main_keyboard())


# ===================== BALANCE =====================

async def cmd_balance(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show wallet balance."""
    user_id = get_user_id(update)
    
    # Get address from command or user's first wallet
    address = None
    if update.message and context.args:
        address = context.args[0]
    else:
        wallet = wallet_service.get_first_wallet(user_id)
        if wallet:
            address = wallet['address']
    
    if not address:
        text = (
            "⚠️ Гаманець не налаштовано\n\n"
            "💡 Просто надішліть адресу гаманця:\n"
            f"• ETH: `0x742d35Cc6634C0532925a3b844Bc9e7595f0bEb`\n"
            f"• BTC: `bc1qxy2kgdygjrsqtzq2n0yrf2493p83kkfjhx0wlh`\n"
            f"• SOL: `HN7cABqLqL8x3z5G4pKz3G8pKz3G8pKz3G8pKz3G8`\n"
            f"• ATOM: `cosmos1abc...`"
        )
        if update.message:
            await update.message.reply_text(text, parse_mode='Markdown')
        else:
            await update.callback_query.edit_message_text(text, parse_mode='Markdown')
        return
    
    # Fetch and display balance
    await show_balance(update, context, address)


async def show_balance(update: Update, context: ContextTypes.DEFAULT_TYPE, address: str):
    """Show balance for specific address."""
    network = wallet_service.detect_network(address)
    
    if not network:
        text = "❌ Невідомий формат адреси"
        if update.message:
            await update.message.reply_text(text)
        else:
            await update.callback_query.edit_message_text(text)
        return
    
    # Fetch balances
    coins = wallet_service.get_balance(address, network)
    
    if not coins:
        text = f"❌ Не вдалося отримати баланс для\n`{address}`"
        if update.message:
            await update.message.reply_text(text, parse_mode='Markdown')
        else:
            await update.callback_query.edit_message_text(text, parse_mode='Markdown')
        return
    
    # Format message
    short_addr = f"{address[:8]}...{address[-6:]}" if len(address) > 20 else address
    total_value = sum(c.value_usd for c in coins)
    
    message = f"💰 *Баланс {network.title()}*\n\n"
    message += f"👛 `{short_addr}`\n\n"
    
    for coin in coins:
        # Balance line
        balance_str = f"{coin.balance:,.8f}" if coin.balance < 1 else f"{coin.balance:,.4f}"
        
        # Price with change
        price_info = ""
        if coin.price_usd:
            price_info = f" ({format_usd(coin.price_usd)})"
            if coin.change_24h is not None:
                emoji = "🟢" if coin.change_24h >= 0 else "🔴"
                price_info += f" {emoji} {abs(coin.change_24h):.1f}%"
        
        # Value
        value_str = f"= {format_usd(coin.value_usd)}" if coin.value_usd > 0 else ""
        
        # Icon
        icons = {'ETH': '💎', 'BTC': '₿', 'SOL': '🌅', 'ATOM': '⚛️', 'USDT': '💵', 'USDC': '💵'}
        icon = icons.get(coin.symbol, '💰')
        
        message += f"{icon} *{coin.symbol}*\n"
        message += f"   `{balance_str}`{price_info}\n"
        if coin.value_usd > 0:
            message += f"   {value_str}\n"
        message += "\n"
    
    message += f"💎 *Всього: {format_usd(total_value)}*\n"
    message += f"🕒 {coins[0].last_updated}"
    
    # Add wallet to user list if not exists
    wallet_service.add_wallet(get_user_id(update), address)
    
    keyboard = [
        [InlineKeyboardButton("🔄 Оновити", callback_data=f'refresh_{address}')],
        [InlineKeyboardButton("📊 Курси", callback_data='prices')],
    ]
    
    if update.message:
        await update.message.reply_text(message, parse_mode='Markdown', reply_markup=InlineKeyboardMarkup(keyboard))
    else:
        try:
            await update.callback_query.edit_message_text(message, parse_mode='Markdown', reply_markup=InlineKeyboardMarkup(keyboard))
        except:
            await update.callback_query.message.reply_text(message, parse_mode='Markdown', reply_markup=InlineKeyboardMarkup(keyboard))


# ===================== PRICES =====================

async def cmd_prices(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show all coin prices."""
    if update.message:
        await show_prices(update, context)
    else:
        await update.callback_query.edit_message_text("⏳ Завантаження курсів...")
        await show_prices(update, context)


async def show_prices(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show coin prices."""
    main_coins = ['ETH', 'BTC', 'SOL', 'ATOM']
    
    message = "📊 *Курси Монет*\n\n"
    
    for symbol in main_coins:
        data = wallet_service._get_price_with_change(symbol)
        price = data.get('price')
        change = data.get('change')
        
        if price:
            icon = {'ETH': '💎', 'BTC': '₿', 'SOL': '🌅', 'ATOM': '⚛️'}.get(symbol, '💰')
            change_str = ""
            if change is not None:
                emoji = "🟢" if change >= 0 else "🔴"
                change_str = f" {emoji} {abs(change):.1f}%"
            
            message += f"{icon} *{symbol}*\n"
            message += f"   Ціна: *${price:,.2f}*{change_str}\n\n"
    
    message += f"🕒 {datetime.now().strftime('%H:%M:%S')}"
    
    keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data='main_menu')]]
    
    if update.message:
        await update.message.reply_text(message, parse_mode='Markdown', reply_markup=InlineKeyboardMarkup(keyboard))
    else:
        try:
            await update.callback_query.edit_message_text(message, parse_mode='Markdown', reply_markup=InlineKeyboardMarkup(keyboard))
        except:
            await update.callback_query.message.reply_text(message, parse_mode='Markdown', reply_markup=InlineKeyboardMarkup(keyboard))


async def cmd_price(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show specific coin price."""
    if not update.message or not context.args:
        await update.message.reply_text("⚠️ Використання: `/price ETH`\n\nПриклад: `/price BTC`", parse_mode='Markdown')
        return
    
    symbol = context.args[0].upper()
    data = wallet_service._get_price_with_change(symbol)
    price = data.get('price')
    change = data.get('change')
    
    if not price:
        await update.message.reply_text(f"❌ Не вдалося отримати ціну для {symbol}")
        return
    
    icon = {'ETH': '💎', 'BTC': '₿', 'SOL': '🌅', 'ATOM': '⚛️'}.get(symbol, '💰')
    change_str = ""
    if change is not None:
        emoji = "🟢" if change >= 0 else "🔴"
        change_str = f"\n📈 24h: {emoji} {change:+.1f}%"
    
    message = f"{icon} *{symbol}*\n\n💵 Ціна: *${price:,.2f}*{change_str}"
    
    await update.message.reply_text(message, parse_mode='Markdown', reply_markup=get_back_keyboard())


# ===================== WALLETS MANAGEMENT =====================

async def cmd_wallets(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show user's wallets."""
    user_id = get_user_id(update)
    wallets = wallet_service.get_wallets(user_id)
    
    if not wallets:
        message = (
            "👛 *Немає гаманців*\n\n"
            "💡 Просто надішліть адресу гаманця, і я його додам!"
        )
        if update.message:
            await update.message.reply_text(message, parse_mode='Markdown', reply_markup=get_main_keyboard())
        else:
            await update.callback_query.edit_message_text(message, parse_mode='Markdown', reply_markup=get_main_keyboard())
        return
    
    message = f"👛 *Ваші Гаманці* ({len(wallets)})\n\n"
    keyboard = []
    
    for i, wallet in enumerate(wallets):
        addr = wallet['address']
        short = f"{addr[:8]}...{addr[-6:]}" if len(addr) > 20 else addr
        network_icon = {'ethereum': '💎', 'bitcoin': '₿', 'solana': '🌅', 'cosmos': '⚛️'}.get(wallet['network'], '💰')
        
        message += f"{network_icon} *{wallet['network'].title()}*\n"
        message += f"   `{short}`\n\n"
        keyboard.append([InlineKeyboardButton(f"📊 {wallet['network'].title()}", callback_data=f'wallet_{i}')])
    
    keyboard.append([InlineKeyboardButton("🔙 Назад", callback_data='main_menu')])
    
    if update.message:
        await update.message.reply_text(message, parse_mode='Markdown', reply_markup=InlineKeyboardMarkup(keyboard))
    else:
        await update.callback_query.edit_message_text(message, parse_mode='Markdown', reply_markup=InlineKeyboardMarkup(keyboard))


async def cmd_remove(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Remove wallet."""
    user_id = get_user_id(update)
    
    if not update.message or not context.args:
        await update.message.reply_text("⚠️ Використання: `/remove <address>`")
        return
    
    address = context.args[0]
    result = wallet_service.remove_wallet(user_id, address)
    
    await update.message.reply_text(result.get('message', result.get('error', 'Готово')), reply_markup=get_main_keyboard())


# ===================== MESSAGE HANDLER =====================

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle text messages - auto-detect and add wallet addresses."""
    if not update.message or not update.message.text:
        return
    
    text = update.message.text.strip()
    network = wallet_service.detect_network(text)
    
    if network:
        # Valid wallet address - show balance
        await show_balance(update, context, text)
        return
    
    # Not an address
    await update.message.reply_text(
        "🤔 Це не схоже на адресу гаманця\n\n"
        "💡 Надішліть адресу однієї з підтримуваних мереж:\n"
        "• Ethereum: `0x...`\n"
        "• Bitcoin: `1...`, `3...`, `bc1...`\n"
        "• Solana: base58 рядок\n"
        "• Cosmos: `cosmos1...`",
        parse_mode='Markdown',
        reply_markup=get_main_keyboard()
    )


# ===================== BUTTON HANDLER =====================

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle button clicks."""
    query = update.callback_query
    try:
        await query.answer()
    except Exception:
        # Ignore expired queries
        pass
    
    data = query.data
    user_id = query.from_user.id
    
    logger.info(f"Button: {data}")
    
    try:
        if data == 'main_menu':
            await query.edit_message_text(
                "💰 *Multi-Chain Wallet Bot*\n\nОберіть дію:",
                parse_mode='Markdown',
                reply_markup=get_main_keyboard()
            )
        
        elif data == 'help':
            await help_cmd(update, context)
        
        elif data == 'my_balance':
            wallet = wallet_service.get_first_wallet(user_id)
            if wallet:
                await show_balance(update, context, wallet['address'])
            else:
                await query.edit_message_text(
                    "⚠️ Немає гаманця\n\nНадішліть адресу гаманця:",
                    reply_markup=get_main_keyboard()
                )
        
        elif data == 'my_wallets':
            await cmd_wallets(update, context)
        
        elif data == 'search_address':
            await query.edit_message_text(
                "🔍 *Пошук Адреси*\n\n"
                "Надішліть адресу гаманця:\n\n"
                "• ETH: `0x...`\n"
                "• BTC: `1...`, `3...`, `bc1...`\n"
                "• SOL: base58\n"
                "• ATOM: `cosmos1...`",
                parse_mode='Markdown',
                reply_markup=get_main_keyboard()
            )
        
        elif data == 'prices':
            await show_prices(update, context)
        
        elif data.startswith('wallet_'):
            idx = int(data.replace('wallet_', ''))
            wallets = wallet_service.get_wallets(user_id)
            if idx < len(wallets):
                await show_balance(update, context, wallets[idx]['address'])
        
        elif data.startswith('refresh_'):
            address = data.replace('refresh_', '')
            await show_balance(update, context, address)
        
        else:
            await query.edit_message_text("❓ Невідома команда", reply_markup=get_main_keyboard())
    
    except Exception as e:
        logger.error(f"Button error: {e}", exc_info=True)
        await query.edit_message_text(f"❌ Помилка: {str(e)}", reply_markup=get_main_keyboard())


# ===================== MAIN =====================

def main() -> None:
    """Start bot."""
    global wallet_service
    
    bot_token = os.getenv('TELEGRAM_BOT_TOKEN')
    default_wallet = os.getenv('WALLET_ADDRESS')
    
    if not bot_token:
        logger.error("❌ TELEGRAM_BOT_TOKEN not found")
        return
    
    wallet_service = MultiChainWalletService()
    
    logger.info(f"🚀 Multi-Chain Wallet Bot starting...")
    logger.info(f"✅ Token: {bot_token[:10]}...")
    
    app = Application.builder().token(bot_token).build()
    
    # Commands
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("balance", cmd_balance))
    app.add_handler(CommandHandler("prices", cmd_prices))
    app.add_handler(CommandHandler("price", cmd_price))
    app.add_handler(CommandHandler("wallets", cmd_wallets))
    app.add_handler(CommandHandler("remove", cmd_remove))
    
    # Button handler
    app.add_handler(CallbackQueryHandler(button_handler))
    
    # Message handler
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    logger.info("✅ Bot is running!")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == '__main__':
    main()
