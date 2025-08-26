import requests
import numpy as np
import time
from datetime import datetime

# टेलीग्राम बॉट सेटअप
BOT_TOKEN = '8261503686:AAFuN0H57q6pn_OgtLjiNWZPnNgNBe6xIiY'
CHAT_ID = '1141123914'

# Telegram message भेजने का function
def send_telegram_message(message):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    data = {
        "chat_id": CHAT_ID,
        "text": message
    }
    try:
        response = requests.post(url, data=data)
        print(f"Message sent: {response.status_code}")
        return response.json()
    except Exception as e:
        print(f"Error sending message: {e}")
        return None

# सही RSI calculation function
def calculate_rsi(prices, period=14):
    if len(prices) <= period:
        return 50  # पर्याप्त डेटा नहीं है
    
    deltas = np.diff(prices)
    gains = np.zeros_like(deltas)
    losses = np.zeros_like(deltas)
    
    gains[deltas > 0] = deltas[deltas > 0]
    losses[deltas < 0] = -deltas[deltas < 0]
    
    # पहले period के लिए औसत gain और loss
    avg_gain = np.mean(gains[:period])
    avg_loss = np.mean(losses[:period])
    
    # बाकी periods के लिए
    for i in range(period, len(gains)):
        avg_gain = (avg_gain * (period - 1) + gains[i]) / period
        avg_loss = (avg_loss * (period - 1) + losses[i]) / period
    
    if avg_loss == 0:
        return 100  # कोई loss नहीं है
    
    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    return rsi

# Binance API से data लाने का function
def get_binance_data(symbol, interval, limit=100):
    url = f'https://api.binance.com/api/v3/klines'
    params = {
        'symbol': symbol,
        'interval': interval,
        'limit': limit
    }
    try:
        response = requests.get(url, params=params, timeout=10)
        data = response.json()
        if isinstance(data, dict) and 'code' in data:
            print(f"API Error: {data}")
            return None
        closes = [float(c[4]) for c in data]  # Closing prices
        return closes
    except Exception as e:
        print(f"Error fetching data for {symbol} {interval}: {e}")
        return None

# Debug के लिए RSI values print करने का function
def print_rsi_values(symbols, intervals):
    for symbol in symbols:
        for interval in intervals:
            closes = get_binance_data(symbol, interval, 50)
            if closes is not None and len(closes) > 14:
                rsi_value = calculate_rsi(closes)
                print(f"{symbol} ({interval}) RSI: {rsi_value:.2f}")
            else:
                print(f"{symbol} ({interval}): Not enough data")

# Main monitoring function
def main():
    symbols = ['BTCUSDT', 'ETHUSDT']
    intervals = ['15m', '1h', '4h']
    
    # Startup message
    send_telegram_message("🤖 Bot restarted successfully! Monitoring BTCUSDT and ETHUSDT.")
    
    # Debug के लिए RSI values print करें
    print("Current RSI values:")
    print_rsi_values(symbols, intervals)
    
    last_check_time = time.time()
    last_message_time = {}
    
    while True:
        try:
            current_time = time.time()
            current_datetime = datetime.now()
            
            # हर 15 minutes में check करें
            if current_time - last_check_time >= 900:  # 900 seconds = 15 minutes
                print(f"\nChecking at {current_datetime.strftime('%H:%M:%S')}")
                last_check_time = current_time
                
                # Good Morning message (8 AM)
                if current_datetime.hour == 8 and current_datetime.minute < 5:
                    send_telegram_message("🌅 Good Morning Ajay Sir! Bot is running smoothly.")
                
                # Good Night message (10 PM)
                if current_datetime.hour == 22 and current_datetime.minute < 5:
                    send_telegram_message("🌙 Good Night Ajay Sir! Bot will continue monitoring.")
                
                # RSI monitoring
                for symbol in symbols:
                    for interval in intervals:
                        closes = get_binance_data(symbol, interval, 50)
                        if closes is None or len(closes) <= 14:
                            print(f"{symbol} ({interval}): Not enough data")
                            continue
                        
                        rsi_value = calculate_rsi(closes)
                        print(f"{symbol} ({interval}) RSI: {rsi_value:.2f}")
                        
                        # RSI 70 से अधिक होने पर अलर्ट भेजें
                        if rsi_value >= 70:
                            key = f"{symbol}_{interval}"
                            
                            # अंतिम message के बाद कम से कम 1 hour का interval
                            if key in last_message_time:
                                time_diff = current_time - last_message_time[key]
                                if time_diff < 3600:  # 1 hour
                                    continue
                            
                            message = f"""
🚨 RSI Alert for {symbol}
📊 Timeframe: {interval}
📈 RSI Value: {rsi_value:.2f}
💰 Last Price: {closes[-1]}
                            """
                            send_telegram_message(message)
                            last_message_time[key] = current_time
                            time.sleep(1)  # Rate limit के लिए
            
            time.sleep(60)  # हर 1 minute में condition check करें
            
        except Exception as e:
            print(f"Error: {e}")
            time.sleep(60)

if __name__ == "__main__":
    main()