import ccxt
import pandas as pd
import os
from datetime import datetime, timedelta
import time

# --- CONFIGURARE ---
SIMBOL = 'BTC/USDT'
# Lista cu toate time-frame-urile pe care le vrem
TIMEFRAMES = ['15m', '30m', '1h', '4h', '1d']
ANI_ISTORIC = 3  # 3 ani de date


def descarca_date_futures(timeframe):
    print(f"\n>>> Încep descărcarea pentru: {timeframe} ...")

    exchange = ccxt.binance({'options': {'defaultType': 'future'}})

    # Calcul data start
    zile_total = ANI_ISTORIC * 365
    data_start = datetime.utcnow() - timedelta(days=zile_total)
    timestamp_start = int(data_start.timestamp() * 1000)

    all_ohlcv = []
    current_timestamp = timestamp_start

    while True:
        try:
            ohlcv = exchange.fetch_ohlcv(SIMBOL, timeframe, since=current_timestamp, limit=1000)
            if not ohlcv: break

            all_ohlcv.extend(ohlcv)
            last_timestamp = ohlcv[-1][0]
            current_timestamp = last_timestamp + 1

            # Oprire la prezent
            if last_timestamp >= int(datetime.utcnow().timestamp() * 1000) - 900000:
                break

            time.sleep(0.1)  # Respectăm API limit

        except Exception as e:
            print(f"Eroare temporară: {e}")
            time.sleep(2)

    # Creare DataFrame
    df = pd.DataFrame(all_ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    df.set_index('timestamp', inplace=True)
    df = df[~df.index.duplicated(keep='first')]  # Elimină duplicate

    return df


def main():
    # Creăm un folder pentru a ține totul organizat
    folder_nume = "date_binance_raw"
    if not os.path.exists(folder_nume):
        os.makedirs(folder_nume)
        print(f"Am creat folderul '{folder_nume}'")

    print(f"--- START COLECTARE DATE COMPLEXE ({ANI_ISTORIC} ANI) ---")

    for tf in TIMEFRAMES:
        df = descarca_date_futures(tf)

        # Salvăm în folderul creat
        cale_fisier = os.path.join(folder_nume, f"BTC_{tf}.csv")
        df.to_csv(cale_fisier)

        print(f" [OK] Salvat {tf}: {len(df)} rânduri în '{cale_fisier}'")

    print("\n" + "=" * 40)
    print(f"SUCCES TOTAL! Toate datele sunt în folderul '{folder_nume}'.")
    print("Putem trece la antrenarea rețelei.")


if __name__ == "__main__":
    main()