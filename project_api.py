import os
from decimal import Decimal, InvalidOperation

import requests

MODE = os.getenv("API_MODE", "demo")


def get_json(url, params, sample):
    if MODE == "demo":
        return sample
    if MODE == "offline":
        raise requests.Timeout()
    if MODE != "live":
        raise ValueError("Проверьте API_MODE")
    result = requests.get(url, params=params, timeout=4)
    result.raise_for_status()
    return result.json()


def load_extra(provider, *args):
    try:
        text, source, url = provider(*args)
        return dict(text=text, source=source, url=url,
                    demo=MODE == "demo", error=None)
    except requests.Timeout:
        message = "Время ожидания истекло. Повторите позже."
    except (KeyError, ValueError, TypeError, InvalidOperation):
        message = "Дополнительные данные недоступны."
    except requests.RequestException:
        message = "Нет связи с внешним сервисом."
    return {"error": message}


def price_usd(price_rub):
    amount = Decimal(str(price_rub))
    if not amount.is_finite() or not 0 <= amount <= 10**12:
        raise ValueError()
    data = get_json(
        "https://api.frankfurter.dev/v2/rate/usd/rub",
        {}, {"rate": 90.0, "date": "2025-01-15"},
    )
    rate = Decimal(str(data["rate"]))
    if not rate.is_finite() or not 0 < rate < 100000:
        raise ValueError()
    text = f"≈ {amount / rate:.2f} USD ({data['date']})"
    return text, "Frankfurter", "https://frankfurter.dev/"
