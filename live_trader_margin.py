import ccxt
import pandas as pd
import numpy as np
import time
from datetime import datetime
import ta  # Libraria de indicatori tehnici
from tensorflow.keras.models import load_model
from sklearn.preprocessing import MinMaxScaler
import sys

# ================= CONFIGURARE "SNIPER" =================
API_KEY = ''
SECRET_KEY = ''

SYMBOL = 'BTC/USDC'  # Perechea sigură pentru EU
TIMEFRAME = '15m'  # Intervalul de timp
TRADE_SIZE_USDC = 12  # Câți USDC pariezi pe un trade (fără levier inclus)
CONFIDENCE_THRESHOLD = 0.80  # Intră doar dacă e 80% sigur

# --- RISK MANAGEMENT ---
STOP_LOSS_PERC = 0.015  # 1.5% mișcare preț (Stop Loss larg pentru volatilitate)
TAKE_PROFIT_PERC = 0.03  # 3.0% Țintă profit
TEST_MODE = False  # <--- PUNE FALSE CAND VREI BANI REALI


# ========================================================

def initialize_exchange():
    exchange = ccxt.binance({
        'apiKey': API_KEY,
        'secret': SECRET_KEY,
        'options': {
            'defaultType': 'margin',  # IMPORTANT: Lucrăm pe Margin
            'adjustForTimeDifference': True
        }
    })
    return exchange


def process_data(df):
    # Aceleași formule ca la antrenament (folosind librăria 'ta')
    # 1. RSI
    rsi_ind = ta.momentum.RSIIndicator(close=df['close'], window=14)
    df['RSI'] = rsi_ind.rsi()

    # 2. MACD
    macd = ta.trend.MACD(close=df['close'])
    df['MACD'] = macd.macd()
    df['MACD_SIGNAL'] = macd.macd_signal()
    df['MACD_DIFF'] = macd.macd_diff()

    # 3. Bollinger
    bb = ta.volatility.BollingerBands(close=df['close'])
    df['BB_HIGH'] = bb.bollinger_hband()
    df['BB_LOW'] = bb.bollinger_lband()

    # 4. ATR
    atr = ta.volatility.AverageTrueRange(high=df['high'], low=df['low'], close=df['close'])
    df['ATR'] = atr.average_true_range()

    # 5. EMA
    df['EMA_50'] = ta.trend.EMAIndicator(close=df['close'], window=50).ema_indicator()
    df['EMA_200'] = ta.trend.EMAIndicator(close=df['close'], window=200).ema_indicator()

    df.dropna(inplace=True)
    return df


def get_market_data(exchange):
    # Avem nevoie de ultimele 200 lumânări pentru ca indicatorii să se calculeze corect
    bars = exchange.fetch_ohlcv(SYMBOL, timeframe=TIMEFRAME, limit=1000)
    df = pd.DataFrame(bars, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    df.set_index('timestamp', inplace=True)
    return process_data(df)


def main():
    print(f"--- PORNIRE BOT: {SYMBOL} (Margin Mode) ---")
    print(f"Mod Testare: {TEST_MODE}")

    exchange = initialize_exchange()

    # Încărcăm Creierul
    try:
        model = load_model('Bitcoin_Sniper_AI.keras')
        print("✅ Model AI încărcat cu succes!")
    except Exception as e:
        print(f"❌ EROARE: Nu găsesc fișierul .keras! {e}")
        sys.exit()

    in_position = False
    entry_price = 0.0

    while True:
        try:
            print(f"\nScanning market la {datetime.now().strftime('%H:%M:%S')}...")

            # 1. Luăm datele
            df = get_market_data(exchange)
            current_price = df['close'].iloc[-1]

            # 2. Pregătim datele pentru AI (Normalizare Live)
            # Re-creăm scaler-ul pe datele recente (Dynamic Scaling) pentru acuratețe maximă
            feature_cols = ['open', 'high', 'low', 'close', 'volume', 'RSI', 'MACD', 'MACD_SIGNAL', 'MACD_DIFF',
                            'BB_HIGH', 'BB_LOW', 'ATR', 'EMA_50', 'EMA_200']
            data_window = df[feature_cols].tail(60).values  # Ultimele 60 lumânări

            scaler = MinMaxScaler(feature_range=(0, 1))
            data_scaled = scaler.fit_transform(data_window)

            # Reshape pentru LSTM (1, 60, features)
            X_input = np.reshape(data_scaled, (1, 60, len(feature_cols)))

            # 3. Predicția
            prediction = model.predict(X_input, verbose=0)[0][0]
            print(f"Preț: {current_price} USDC | Probabilitate AI (LONG): {prediction:.4f}")

            # 4. Logica de Trading
            if in_position:
                # --- VERIFICARE EXIT (Risk Management) ---
                pct_change = (current_price - entry_price) / entry_price

                # Take Profit
                if pct_change >= TAKE_PROFIT_PERC:
                    print(f"💰 TAKE PROFIT ATINS! (+{pct_change * 100:.2f}%)")
                    if not TEST_MODE:
                        # Auto-Repay închide datoria automat
                        exchange.create_order(SYMBOL, 'market', 'sell', amount_btc,
                                              params={'sideEffectType': 'AUTO_REPAY'})
                    in_position = False

                # Stop Loss
                elif pct_change <= -STOP_LOSS_PERC:
                    print(f"🛑 STOP LOSS ATINS! ({pct_change * 100:.2f}%)")
                    if not TEST_MODE:
                        exchange.create_order(SYMBOL, 'market', 'sell', amount_btc,
                                              params={'sideEffectType': 'AUTO_REPAY'})
                    in_position = False

            else:
                # --- VERIFICARE ENTRY ---
                if prediction > CONFIDENCE_THRESHOLD:
                    print("🚀 SEMNAL DETECTAT! Initiere tranzacție...")

                    if not TEST_MODE:
                        # Calculăm cât BTC cumpărăm de 20 USDC
                        amount_btc = TRADE_SIZE_USDC / current_price

                        # Executăm BUY cu MARGIN (Împrumut Automat)
                        order = exchange.create_order(SYMBOL, 'market', 'buy', amount_btc,
                                                      params={'sideEffectType': 'MARGIN_BUY'})
                        print(f"✅ ORDIN EXECUTAT: Cumpărat {amount_btc} BTC la {current_price}")
                        entry_price = float(order['price']) if order['price'] else current_price
                    else:
                        print(f"🧪 [TEST] Aș fi cumpărat la {current_price}")
                        entry_price = current_price
                        amount_btc = TRADE_SIZE_USDC / current_price  # Simulat

                    in_position = True

            # Așteptăm 15 minute până la următoarea lumânare (sau verificăm mai des prețul?)
            # Pentru safety, verificăm la fiecare 30 secunde prețul pentru Stop Loss,
            # dar AI-ul îl întrebăm doar la final de lumânare.
            # (Simplificat pentru acest script: pauză 60 secunde)
            time.sleep(60)

        except Exception as e:
            print(f"Eroare în buclă: {e}")
            time.sleep(10)


if __name__ == "__main__":
    main()