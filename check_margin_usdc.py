import ccxt
import sys

# --- CONFIGURARE ---
# Pune cheile tale aici
API_KEY = 'XTvLCNfGjlKtnAEH2ilS9Ixo5XDSgPKnUY1oqsRtss0w2z8IzZZB1xSEVx0c41zi'
SECRET_KEY = '3HTJG0FIQGRrtj1jmoaiagGmpEbsn4eYoSPxoGzGBKxJE6tvvAa2CT06sWYRgQWb'


def check_margin_access():
    print("--- DIAGNOSTIC BINANCE MARGIN (USDC) ---")

    # 1. Conectare
    try:
        exchange = ccxt.binance({
            'apiKey': API_KEY,
            'secret': SECRET_KEY,
            'options': {
                'defaultType': 'margin',  # Îi spunem să se uite DOAR la Margin
            }
        })

        # Încărcăm piețele ca să vedem regulile
        print("1. Se încarcă piețele...")
        markets = exchange.load_markets()

    except Exception as e:
        print(f"❌ EROARE CONEXIUNE: {e}")
        print("Verifică dacă ai bifat 'Enable Spot & Margin Trading' la chei.")
        return

    # 2. Verificare Pereche BTC/USDC pe Margin
    symbol = 'BTC/USDC'
    if symbol in markets:
        market_info = markets[symbol]
        is_margin = market_info.get('margin', False)
        print(f"2. Perechea {symbol}: {'✅ ACTIVĂ pe Margin' if is_margin else '❌ NU e pe Margin'}")

        if not is_margin:
            print("⚠️ ATENȚIE: Perechea BTC/USDC nu pare disponibilă pe Margin. Verifică pe site.")
    else:
        print(f"❌ Perechea {symbol} nu a fost găsită!")

    # 3. Verificare Balanță USDC în portofelul Margin
    try:
        print("3. Verificare fonduri...")
        balance = exchange.fetch_balance()

        # Căutăm specific în totalul de Margin
        usdc_balance = balance['total'].get('USDC', 0.0)
        usdc_free = balance['free'].get('USDC', 0.0)

        print(f"\n--- REZULTAT PORTOFEL MARGIN ---")
        print(f"💰 Total USDC: {usdc_balance}")
        print(f"✅ Disponibil Trade: {usdc_free}")

        if usdc_free > 5:
            print("\n✅ CONCLUZIE: Totul este VERDE. Putem porni robotul.")
        else:
            print("\n⚠️ ATENȚIE: Ai acces, dar nu ai fonduri în MARGIN WALLET.")
            print("Mută USDC din Spot în Margin (Cross) folosind butonul 'Transfer' din Binance.")

    except Exception as e:
        print(f"❌ EROARE LA CITIREA BALANȚEI: {e}")
        print("Posibil ca IP-ul să nu fie whitelistat sau permisiunile greșite.")


if __name__ == "__main__":
    check_margin_access()