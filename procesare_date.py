import pandas as pd
import ta  # Libraria noua
import os
import glob

# --- CONFIGURARE ---
FOLDER_INTRARE = "date_binance_raw"
FOLDER_IESIRE = "date_procesate"


def proceseaza_fisier(cale_fisier):
    nume_fisier = os.path.basename(cale_fisier)
    print(f" Procesez: {nume_fisier}...")

    # 1. Încărcăm datele
    df = pd.read_csv(cale_fisier, index_col='timestamp', parse_dates=True)

    # Verificăm să avem date suficiente
    if len(df) < 200:
        print(f"Prea puține date în {nume_fisier}, sărim peste.")
        return

    # 2. Calculăm Indicatorii Tehnici (folosind librăria 'ta')

    # RSI (Momentum)
    rsi_indicator = ta.momentum.RSIIndicator(close=df['close'], window=14)
    df['RSI'] = rsi_indicator.rsi()

    # MACD (Trend)
    macd_object = ta.trend.MACD(close=df['close'], window_slow=26, window_fast=12, window_sign=9)
    df['MACD'] = macd_object.macd()
    df['MACD_SIGNAL'] = macd_object.macd_signal()
    df['MACD_DIFF'] = macd_object.macd_diff()

    # Bollinger Bands (Volatilitate)
    bollinger = ta.volatility.BollingerBands(close=df['close'], window=20, window_dev=2)
    df['BB_HIGH'] = bollinger.bollinger_hband()
    df['BB_LOW'] = bollinger.bollinger_lband()

    # ATR (Average True Range) - pentru Stop Loss
    atr_indicator = ta.volatility.AverageTrueRange(high=df['high'], low=df['low'], close=df['close'], window=14)
    df['ATR'] = atr_indicator.average_true_range()

    # SMA / EMA (Medii Mobile)
    df['EMA_50'] = ta.trend.EMAIndicator(close=df['close'], window=50).ema_indicator()
    df['EMA_200'] = ta.trend.EMAIndicator(close=df['close'], window=200).ema_indicator()

    # 3. Curățenie (ștergem primele rânduri care au NaN din cauza calculelor)
    df.dropna(inplace=True)

    # 4. Salvare
    cale_iesire = os.path.join(FOLDER_IESIRE, f"PROC_{nume_fisier}")
    df.to_csv(cale_iesire)
    print(f" [OK] Salvat în: {cale_iesire} | Rânduri rămase: {len(df)}")


def main():
    if not os.path.exists(FOLDER_IESIRE):
        os.makedirs(FOLDER_IESIRE)

    fisiere = glob.glob(os.path.join(FOLDER_INTRARE, "*.csv"))

    print(f"--- START PROCESARE DATE ({len(fisiere)} fișiere) ---")

    for fisier in fisiere:
        try:
            proceseaza_fisier(fisier)
        except Exception as e:
            print(f"Eroare la {fisier}: {e}")

    print("\n" + "=" * 40)
    print("SUCCES! Datele sunt gata de antrenament.")


if __name__ == "__main__":
    main()