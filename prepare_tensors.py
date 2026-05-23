import pandas as pd
import numpy as np
from sklearn.preprocessing import MinMaxScaler
import joblib  # Pentru a salva scaler-ul (ne trebuie la Live Trading)
import os

# --- CONFIGURARE HIGH-END ---
FISIER_INTRARE = "date_procesate/PROC_BTC_15m.csv"
FOLDER_IESIRE = "date_tensorizate"
WINDOW_SIZE = 60  # AI-ul se uită la ultimele 60 de lumânări (15h) pentru a lua o decizie
FUTURE_TARGET = 4  # Încercăm să prezicem ce se întâmplă peste 4 lumânări (1 oră)
TARGET_PROFIT = 0.005  # Țintim o mișcare de 0.5% (cu leverage 5x = 2.5% profit)


def prepare_data():
    if not os.path.exists(FOLDER_IESIRE):
        os.makedirs(FOLDER_IESIRE)

    print(f"--- Încărcare date din {FISIER_INTRARE} ---")
    df = pd.read_csv(FISIER_INTRARE, index_col='timestamp', parse_dates=True)

    # 1. CREAREA ȚINTEI (LABELING) - Partea "Sniper"
    # Calculăm prețul peste 'FUTURE_TARGET' lumânări
    df['future_close'] = df['close'].shift(-FUTURE_TARGET)

    # Definim regula: 1 (BUY) dacă prețul viitor e mai mare cu TARGET_PROFIT%, altfel 0
    # Aici AI-ul învață doar intrările perfecte.
    df['target'] = (df['future_close'] > df['close'] * (1 + TARGET_PROFIT)).astype(int)

    # Ștergem coloana auxiliară și ultimele rânduri care nu au viitor (NaN)
    df.drop(columns=['future_close'], inplace=True)
    df.dropna(inplace=True)

    # Separăm Input-ul (X) de Țintă (y)
    # X sunt toate coloanele (Open, Close, RSI, MACD...) MAI PUȚIN 'target'
    feature_cols = [c for c in df.columns if c != 'target']
    X_raw = df[feature_cols].values
    y_raw = df['target'].values

    print(f"Total date disponibile: {len(df)}")
    print(f"Din care oportunități profitabile (Clasa 1): {sum(y_raw)} ({sum(y_raw) / len(y_raw) * 100:.2f}%)")

    # 2. SCALAREA (0 la 1)
    # Important: Salvăm scaler-ul ca să îl folosim la robotul live!
    scaler = MinMaxScaler(feature_range=(0, 1))
    X_scaled = scaler.fit_transform(X_raw)

    joblib.dump(scaler, os.path.join(FOLDER_IESIRE, "scaler_live.save"))
    print("Scaler salvat pentru producție.")

    # 3. SECVENȚIEREA (Sliding Window)
    # Transformăm tabelul 2D în cub 3D [Samples, TimeSteps, Features]
    X_sequences = []
    y_labels = []

    print("Generez secvențele temporale (poate dura 1-2 min)...")
    for i in range(len(X_scaled) - WINDOW_SIZE):
        # Luăm o fereastră de 60 de linii
        window = X_scaled[i: i + WINDOW_SIZE]
        # Luăm target-ul asociat ultimei linii din fereastră
        label = y_raw[i + WINDOW_SIZE - 1]

        X_sequences.append(window)
        y_labels.append(label)

    X_sequences = np.array(X_sequences)
    y_labels = np.array(y_labels)

    # 4. SPLIT TRAIN / TEST (Nu random! Ci cronologic)
    # Primele 80% date pt antrenare, ultimele 20% pt testare
    split_idx = int(len(X_sequences) * 0.85)

    X_train, X_test = X_sequences[:split_idx], X_sequences[split_idx:]
    y_train, y_test = y_labels[:split_idx], y_labels[split_idx:]

    # 5. SALVARE FINALĂ (.npy)
    np.save(os.path.join(FOLDER_IESIRE, "X_train.npy"), X_train)
    np.save(os.path.join(FOLDER_IESIRE, "y_train.npy"), y_train)
    np.save(os.path.join(FOLDER_IESIRE, "X_test.npy"), X_test)
    np.save(os.path.join(FOLDER_IESIRE, "y_test.npy"), y_test)

    print("-" * 40)
    print(f"SUCCES! Date pregătite în '{FOLDER_IESIRE}'")
    print(f"Forma datelor de antrenament: {X_train.shape}")
    print("Ex: (Nr. Exemple, 60 lumânări, Nr. Indicatori)")
    print("Ești gata de CLOUD TRAINING!")


if __name__ == "__main__":
    prepare_data()