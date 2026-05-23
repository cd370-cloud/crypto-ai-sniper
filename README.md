Crypto AI Sniper
Bot automat de tranzactionare pe Binance Margin, bazat pe o retea neurala (LSTM) si indicatori tehnici.

Functionalitati
Colectare Date: Descarca date istorice OHLCV de pe Binance.

Feature Engineering: Calculeaza indicatori tehnici (RSI, MACD, Bollinger Bands, ATR, EMA).

Model Deep Learning: Foloseste o retea neurala LSTM pentru a prezice miscarile de pret pe baza secventelor de date 3D (Sliding Window).

Live Trading: Executa tranzactii in timp real pe Binance Margin cu management automat al riscului (Stop-Loss 1.5%, Take-Profit 3%).

Tehnologii Folosite
Limbaj: Python

AI/ML: TensorFlow (Keras), Scikit-learn

Date/Matematica: Pandas, NumPy

API Tranzactionare: CCXT

Indicatori: libraria ta

Structura Proiectului
download_date.py - Preia datele istorice de piata.

procesare_date.py - Curata datele si genereaza indicatorii tehnici.

prepare_tensors.py - Scaleaza datele (MinMaxScaler) si creeaza secventele pentru antrenarea LSTM.

live_trader_margin.py - Botul principal de executie pentru tranzactionare live.

check_margin_usdc.py - Verifica accesul API si balanta portofelului Margin.
