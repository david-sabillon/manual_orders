import time
import json
import hmac
import hashlib
import requests
from datetime import datetime
from . parameters import get_config

def get_qty_constraints(symbol):
    """Obtiene la cantidad mínima y el paso permitido para un símbolo desde la API de Bybit."""
    url = "https://api.bybit.com/v5/market/instruments-info"
    params = {
        "category": "linear",
        "symbol": symbol
    }

    try:
        response = requests.get(url, params=params)
        if response.status_code == 200:
            data = response.json()
            if data.get("retCode") == 0:
                items = data.get("result", {}).get("list", [])
                if items:
                    min_qty = float(items[0].get("lotSizeFilter", {}).get("minOrderQty", 0))
                    qty_step = float(items[0].get("lotSizeFilter", {}).get("qtyStep", 0.001))
                    return min_qty, qty_step
            else:
                print(f"API error get_qty_constraints: {data.get('retMsg')}")
        else:
            print(f"HTTP error get_qty_constraints: {response.text}")
    except Exception as e:
        print(f"Excepción al obtener restricciones de cantidad: {e}")
    return None, None

def send_market_order(symbol, side, stop_loss, qty, max_retries=5, wait_time=6):
    """Envía una orden de mercado con stop loss al API de Bybit."""
    config = get_config()
    api_key = config['api_key']
    api_secret = config['api_secret']
    url = config['url_order']

    for attempt in range(1, max_retries + 1):
        try:
            timestamp = str(int(time.time() * 1000))
            recv_window = '5000'

            order_data = {
                'category': 'linear',
                'symbol': symbol,
                'side': side,
                'orderType': 'Market',
                'qty': str(qty),
                'timeInForce': 'IOC',
                'reduceOnly': 'false',
                'closeOnTrigger': 'false',
                'stopLoss': str(stop_loss)
            }

            body = json.dumps(order_data, separators=(',', ':'))
            payload = f"{timestamp}{api_key}{recv_window}{body}"
            signature = hmac.new(api_secret.encode(), payload.encode(), hashlib.sha256).hexdigest()

            headers = {
                'Content-Type': 'application/json',
                'X-BAPI-API-KEY': api_key,
                'X-BAPI-TIMESTAMP': timestamp,
                'X-BAPI-SIGN': signature,
                'X-BAPI-RECV-WINDOW': recv_window
            }

            result = requests.post(url, headers=headers, data=body)
            print(f"Intento {attempt}: Status {result.status_code}")
            if result.status_code == 200:
                resp = result.json()
                if resp.get('retCode') == 0:
                    print(f"Orden de mercado enviada: {resp}")
                    return True
                else:
                    print(f"Error API orden mercado: {resp.get('retMsg')}")
            else:
                print(f"Error HTTP orden mercado: {result.text}")

        except Exception as e:
            print(f"Excepción orden mercado (intento {attempt}): {e}")

        time.sleep(wait_time)

    print('No se pudo enviar la orden de mercado después de varios intentos.')
    return False

def send_limit_order(symbol, side, price, qty, max_retries=5, wait_time=6):
    """Envía una orden limit (take profit) al API de Bybit."""
    config = get_config()
    api_key = config['api_key']
    api_secret = config['api_secret']
    url = config['url_order']

    tp_side = 'Sell' if side == 'Buy' else 'Buy'

    for attempt in range(1, max_retries + 1):
        try:
            timestamp = str(int(time.time() * 1000))
            recv_window = '5000'

            tp_data = {
                'category': 'linear',
                'symbol': symbol,
                'side': tp_side,
                'orderType': 'Limit',
                'qty': str(qty),
                'price': str(price),
                'timeInForce': 'GTC',
                'reduceOnly': 'true',
                'closeOnTrigger': 'false'
            }

            body = json.dumps(tp_data, separators=(',', ':'))
            payload = f"{timestamp}{api_key}{recv_window}{body}"
            signature = hmac.new(api_secret.encode(), payload.encode(), hashlib.sha256).hexdigest()

            headers = {
                'Content-Type': 'application/json',
                'X-BAPI-API-KEY': api_key,
                'X-BAPI-TIMESTAMP': timestamp,
                'X-BAPI-SIGN': signature,
                'X-BAPI-RECV-WINDOW': recv_window
            }

            result = requests.post(url, headers=headers, data=body)
            print(f"Intento {attempt} TP: Status {result.status_code}")
            if result.status_code == 200:
                resp = result.json()
                if resp.get('retCode') == 0:
                    print(f"Take profit enviado ({price}): {resp}")
                    return True
                else:
                    print(f"Error API TP: {resp.get('retMsg')}")
            else:
                print(f"Error HTTP TP: {result.text}")

        except Exception as e:
            print(f"Excepción TP (intento {attempt}): {e}")

        time.sleep(wait_time)

    print('No se pudo enviar el TP después de varios intentos.')
    return False

def send_telegram_notification(message):
    bot_token = '7528633203:AAEo8vtURhFZrAkbh1gaf6f-ChYaQ95YoHk'
    chat_id = '6207700505'
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    try:
        requests.post(url, data={'chat_id': chat_id, 'text': message})
    except Exception as e:
        print(f"Error al enviar mensaje a Telegram: {e}")

def is_position_open(symbol, max_retries=5, wait_time=6):
    """Verifica si hay posición abierta para el símbolo dado."""
    config = get_config()
    api_key = config['api_key']
    api_secret = config['api_secret']
    url_pos = config.get('url_position')

    for attempt in range(1, max_retries + 1):
        try:
            timestamp = str(int(time.time() * 1000))
            recv_window = '5000'
            params = {'category': 'linear', 'symbol': symbol}
            query = '&'.join(f"{k}={v}" for k, v in params.items())
            payload = f"{timestamp}{api_key}{recv_window}{query}"
            signature = hmac.new(api_secret.encode(), payload.encode(), hashlib.sha256).hexdigest()

            headers = {
                'Content-Type': 'application/json',
                'X-BAPI-API-KEY': api_key,
                'X-BAPI-TIMESTAMP': timestamp,
                'X-BAPI-SIGN': signature,
                'X-BAPI-RECV-WINDOW': recv_window
            }

            resp = requests.get(url_pos, headers=headers, params=params)
            if resp.status_code == 200:
                data = resp.json()
                if data.get('retCode') == 0:
                    lst = data.get('result', {}).get('list', [])
                    if lst and float(lst[0].get('size', 0)) > 0:
                        print(f"{symbol}: La posición continua activa.")
                        return True
                    return False
                else:
                    print(f"API error posición: {data.get('retMsg')}")
            else:
                print(f"HTTP error posición: {resp.text}")
        except Exception as e:
            print(f"Error posición (intento {attempt}): {e}")
        time.sleep(wait_time)
    print('No se pudo verificar posición. Asumiendo cerrada.')
    return False

def get_entry_price(symbol, max_retries=3, wait_time=6):
    """Obtiene el precio de entrada de la posición abierta (o None si no está disponible)."""
    config = get_config()
    api_key = config['api_key']
    api_secret = config['api_secret']
    url_pos = config.get('url_position')

    for _ in range(max_retries):
        try:
            timestamp = str(int(time.time() * 1000))
            recv_window = '5000'
            params = {'category': 'linear', 'symbol': symbol}
            query = '&'.join(f"{k}={v}" for k, v in params.items())
            payload = f"{timestamp}{api_key}{recv_window}{query}"
            signature = hmac.new(api_secret.encode(), payload.encode(), hashlib.sha256).hexdigest()

            headers = {
                'Content-Type': 'application/json',
                'X-BAPI-API-KEY': api_key,
                'X-BAPI-TIMESTAMP': timestamp,
                'X-BAPI-SIGN': signature,
                'X-BAPI-RECV-WINDOW': recv_window
            }

            resp = requests.get(url_pos, headers=headers, params=params)
            if resp.status_code == 200:
                data = resp.json()
                if data.get('retCode') == 0 and data.get('result', {}).get('list'):
                    entry = float(data['result']['list'][0].get('entryPrice', 0))
                    return entry if entry > 0 else None
        except Exception:
            pass
        time.sleep(wait_time)
    return None

def modify_stop_loss(symbol, side, new_stop, max_retries=5, wait_time=2):
    """Modifica el stop loss de la posición a un nuevo precio."""
    config = get_config()
    api_key = config['api_key']
    api_secret = config['api_secret']
    url_stop = config.get('url_trading_stop')  # Debe definirse en config.json

    for attempt in range(1, max_retries + 1):
        try:
            timestamp = str(int(time.time() * 1000))
            recv_window = '5000'
            payload_data = {
                'category': 'linear',
                'symbol': symbol,
                'stopLoss': str(new_stop),
                'takeProfit': '',
                'tpTriggerBy': 'MarkPrice',
                'slTriggerBy': 'MarkPrice'
            }
            body = json.dumps(payload_data, separators=(',', ':'))
            payload = f"{timestamp}{api_key}{recv_window}{body}"
            signature = hmac.new(api_secret.encode(), payload.encode(), hashlib.sha256).hexdigest()

            headers = {
                'Content-Type': 'application/json',
                'X-BAPI-API-KEY': api_key,
                'X-BAPI-TIMESTAMP': timestamp,
                'X-BAPI-SIGN': signature,
                'X-BAPI-RECV-WINDOW': recv_window
            }

            resp = requests.post(url_stop, headers=headers, data=body)
            if resp.status_code == 200 and resp.json().get('retCode') == 0:
                print(f"Stop loss modificado a {new_stop}")
                return True
            else:
                print(f"Error modificar SL: {resp.text}")
        except Exception as e:
            print(f"Excepción modificar SL (intento {attempt}): {e}")
        time.sleep(wait_time)
    print('No se pudo modificar el stop loss.')
    return False

def get_kline_data(symbol, interval='15', limit=1):
    """
    Descarga los datos OHLC de velas desde Bybit.
    Intervalo debe ser en minutos como string: '1', '3', '5', '15', '30', '60', etc.
    """
    config = get_config()
    url = "https://api-demo.bybit.com/v5/market/kline"
    params = {
        "category": "linear",
        "symbol": symbol,
        "interval": interval,
        "limit": str(limit)
    }

    try:
        response = requests.get(url, params=params)
        if response.status_code == 200:
            data = response.json()
            if data.get("retCode") == 0 and "list" in data.get("result", {}):
                candles = data["result"]["list"]
                return [  # Formateamos los valores en un dict más usable
                    {
                        "timestamp": int(c[0]),
                        "open": float(c[1]),
                        "high": float(c[2]),
                        "low": float(c[3]),
                        "close": float(c[4]),
                        "volume": float(c[5])
                    }
                    for c in candles
                ]
            else:
                print(f"Error en datos de velas: {data.get('retMsg')}")
        else:
            print(f"Error HTTP al obtener velas: {response.text}")
    except Exception as e:
        print(f"Excepción al obtener datos de vela: {e}")

    return []

def last_close_price(symbol):
    last_5m_bar = get_kline_data(symbol, '5', 1)
    if last_5m_bar:
        return last_5m_bar[0]['close']  # devuelve directamente el cierre
    else:
        print("No se pudo obtener la última vela de 5 minutos.")
        return None

def main():
    config = get_config()
    symbol = input("Ingrese el nombre del criptoactivo (e.j. ETHUSDT): ").strip().upper()
    direction = input("Ingrese la dirección del mercado (LONG o SHORT): ").strip().upper()
    side = 'Buy' if direction == 'LONG' else 'Sell'

    # 1) Solicitar Stop Loss
    stop_loss = float(input("Ingrese el precio del stop loss: "))

    # Imprimir el último precio de cierre para referencia de punto de entrada y Breakeven
    last_reference_price = last_close_price(symbol)
    if last_reference_price is not None:
        print(f"Último precio de cierre en 5 minutos: {last_reference_price}")

    # 2) Obtener precio de entrada o pedir manualmente para poder calcular el riesgo
    entry_price = get_entry_price(symbol)
    if entry_price is not None:
        breakeven_price = entry_price
    else:
        breakeven_price = float(input("Ingrese el precio de entrada y potencial breakeven: "))
    print(f"Precio de breakeven establecido en: {breakeven_price}")

    # 3) Calcular la cantidad basada en riesgo fijo ($40 por operación)
    diff = abs(breakeven_price - stop_loss)
    if diff == 0:
        print("Error: La diferencia entre precio de entrada y stop loss es cero.")
        return

    raw_qty = 80 / diff  # riesgo fijo de 40 USD
    # Validar y ajustar la cantidad según restricciones de Bybit
    min_qty, qty_step = get_qty_constraints(symbol)

    from math import floor
    qty_input = raw_qty
    if qty_step:
        qty_input = round(floor(qty_input / qty_step) * qty_step, 8)
        if qty_input == 0:  # seguridad por si el raw_qty < qty_step
            qty_input = qty_step

    if min_qty is not None and qty_input < min_qty:
        print(f"La cantidad calculada ({qty_input}) es menor que el mínimo permitido ({min_qty}) para {symbol}.")
        return

    # Mostrar en pantalla la cantidad final a operar
    print(f"Cantidad a operar (qty): {qty_input}")

    config['qty'] = qty_input  # si en otra parte del sistema se usa

    num_targets = int(input("¿Cuántos targets desea definir? (1-4): "))
    breakeven_target = int(input("¿En qué número de take profit quiere definir el breakeven? (e.j. 3): "))

    targets = []
    for i in range(1, num_targets + 1):
        p = float(input(f"Precio del target_{i}: "))
        targets.append(p)

    # Cálculo automático de cantidades por target
    qty_por_target = round(qty_input / num_targets, 8)
    qtys = [qty_por_target] * num_targets
    # Obtener qtyStep para redondear cada target individualmente
    _, qty_step = get_qty_constraints(symbol)
    if qty_step:
        from math import floor
        qtys = [round(floor(q / qty_step) * qty_step, 8) for q in qtys]
        print(f"Targets ajustados automáticamente según qtyStep ({qty_step}):", qtys)

    # Enviar orden de mercado con SL
    if not send_market_order(symbol, side, stop_loss, qty_input):
        return

    # Enviar órdenes de take profit
    for tp_price, tp_qty in zip(targets, qtys):
        send_limit_order(symbol, side, tp_price, tp_qty)

    executed = [False] * num_targets
    while True:
        now = datetime.now()
        if now.minute == 1 and now.second == 3:
            print(f"Ejecutando ciclo de quince minutos en: {now}")
            data = get_kline_data(symbol, '15', 2)
            if not data:
                print("No hay suficientes datos en el gráfico de 15 minutos.")
                return
            candle = data[1]
            high = float(candle['high'])
            low = float(candle['low'])

            for idx, (tp_price, tp_qty) in enumerate(zip(targets, qtys)):
                if not executed[idx]:
                    if (side == 'Buy' and high >= tp_price) or (side == 'Sell' and low <= tp_price):
                        executed[idx] = True
                        msg = f"{symbol}: Target {idx + 1} ejecutado a precio {tp_price}"
                        print(msg)
                        send_telegram_notification(msg)
                        if idx + 1 == breakeven_target:
                            # Movemos SL a breakeven
                            modify_stop_loss(symbol, side, breakeven_price)
                            msg2 = f"{symbol}: Stop loss movido a breakeven: {breakeven_price}"
                            print(msg2)
                            send_telegram_notification(msg2)

            if not is_position_open(symbol):
                msg = f"{symbol}:La posición ya no está activa. Terminando programa."
                print(msg)
                send_telegram_notification(msg)
                break

        time.sleep(1)
