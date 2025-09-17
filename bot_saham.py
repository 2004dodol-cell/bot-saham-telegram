import os
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes
import yfinance as yf
import pandas as pd
import ta
from datetime import datetime
import logging
import time
import requests

# Setup logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Token dari environment variable
TOKEN = os.getenv('8197578763:AAFaOwiYgpKEF6d4daeLDfnZnPWqqZC2nW8')
SAHAM_LIST = ['BBRI.JK', 'BBCA.JK', 'TLKM.JK', 'ASII.JK', 'GOTO.JK']

# Test Token
def test_bot_token(token):
    print("🔍 Testing token bot...")
    url = f"https://api.telegram.org/bot{token}/getMe"
    try:
        response = requests.get(url, timeout=10)
        data = response.json()
        if data.get('ok'):
            bot_info = data['result']
            print("✅ Token valid!")
            return True
        else:
            print("❌ Token tidak valid")
            return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

# Analisis Saham
def analyze_stock(ticker):
    try:
        stock = yf.Ticker(ticker)
        hist = stock.history(period="30d")
        
        if hist.empty or len(hist) < 20:
            return None
            
        hist['rsi'] = ta.momentum.RSIIndicator(hist['Close']).rsi()
        macd = ta.trend.MACD(hist['Close'])
        hist['macd'] = macd.macd()
        hist['macd_signal'] = macd.macd_signal()
        hist['ma20'] = hist['Close'].rolling(window=20).mean()
        
        latest = hist.iloc[-1]
        prev = hist.iloc[-2] if len(hist) > 1 else latest
        
        # Analisis sederhana
        price_change = ((latest['Close'] - prev['Close']) / prev['Close']) * 100
        
        if price_change > 2 and latest['rsi'] < 70:
            rekomendasi, alasan = "Beli", "Trend positif dan RSI aman"
        elif price_change < -2:
            rekomendasi, alasan = "Hindari", "Trend negatif"
        else:
            rekomendasi, alasan = "Pantau", "Kondisi netral"
        
        info = f"Harga: Rp {latest['Close']:,.0f} | Change: {price_change:+.1f}% | RSI: {latest['rsi']:.1f}"
        
        return {
            'ticker': ticker.replace('.JK', ''),
            'rekomendasi': rekomendasi,
            'alasan': alasan,
            'info': info
        }
        
    except Exception as e:
        return None

def get_rekomendasi_saham():
    rekomendasi_list = []
    for ticker in SAHAM_LIST:
        result = analyze_stock(ticker)
        if result:
            rekomendasi_list.append(result)
        time.sleep(1)
    return rekomendasi_list

# Handlers
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    await update.message.reply_text(
        f'Halo {user.first_name}! 🤖\nBot Analisis Saham siap membantu!',
        parse_mode='Markdown'
    )

async def rekomendasi_saham(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text('📈 Mengambil data saham...')
    try:
        hasil = get_rekomendasi_saham()
        if not hasil:
            await update.message.reply_text('❌ Gagal mengambil data')
            return
        
        pesan = "📊 Rekomendasi Saham:\n\n"
        for item in hasil:
            emoji = "🟢" if item['rekomendasi'] == "Beli" else "🔴" if item['rekomendasi'] == "Hindari" else "🟡"
            pesan += f"{emoji} {item['ticker']}: {item['rekomendasi']}\n"
            pesan += f"   {item['info']}\n\n"
        
        await update.message.reply_text(pesan, parse_mode='Markdown')
    except Exception as e:
        await update.message.reply_text('❌ Error memproses data')

async def analisis_saham(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text('❌ Format: /saham KODE\nContoh: /saham BBCA')
        return
    
    ticker = context.args[0].upper() + '.JK'
    await update.message.reply_text(f'🔍 Analisis {ticker}...')
    
    try:
        result = analyze_stock(ticker)
        if not result:
            await update.message.reply_text(f'❌ Gagal analisis {ticker}')
            return
        
        emoji = "🟢" if result['rekomendasi'] == "Beli" else "🔴" if result['rekomendasi'] == "Hindari" else "🟡"
        pesan = f"{emoji} {result['ticker']}: {result['rekomendasi']}\n{result['info']}\nAlasan: {result['alasan']}"
        await update.message.reply_text(pesan, parse_mode='Markdown')
    except Exception as e:
        await update.message.reply_text('❌ Error analisis')

async def bantuan(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🤖 Bot Analisis Saham\n\n"
        "Perintah:\n"
        "/start - Memulai bot\n"
        "/rekomendasi - Analisis saham\n"
        "/saham KODE - Analisis saham tertentu\n"
        "/help - Bantuan\n\n"
        "Contoh: /saham BBCA",
        parse_mode='Markdown'
    )

# Main
def main():
    if not TOKEN:
        print("❌ TELEGRAM_TOKEN not set")
        return
    
    if not test_bot_token(TOKEN):
        print("❌ Token invalid")
        return
    
    application = ApplicationBuilder().token(TOKEN).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("rekomendasi", rekomendasi_saham))
    application.add_handler(CommandHandler("saham", analisis_saham))
    application.add_handler(CommandHandler("help", bantuan))
    application.add_handler(CommandHandler("bantuan", bantuan))
    
    print("✅ Bot started on Railway!")
    application.run_polling()

if __name__ == '__main__':
    main()