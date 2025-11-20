
import json
import time
import datetime as dt
import pytz
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By

URL = "https://energy-ua.info/cherga/2-2"
FILE = "schedule.json"

# Київська часова зона
KYIV_TZ = pytz.timezone('Europe/Kyiv')

def get_kyiv_time():
    """Повертає поточний час за київським часом"""
    return dt.datetime.now(KYIV_TZ)

def get_driver():
    options = Options()
    options.add_argument('--headless=new')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--disable-gpu')
    options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
    return webdriver.Chrome(options=options)

def main():
    now = get_kyiv_time()
    print(f"Парсер запущено о {now.strftime('%H:%M')}")
    driver = None
    try:
        driver = get_driver()
        driver.get(URL)
        time.sleep(10)

        container = driver.find_element(By.CLASS_NAME, "periods_items")
        spans = container.find_elements(By.TAG_NAME, "span")

        periods = []
        for span in spans:
            b_tags = span.find_elements(By.TAG_NAME, "b")
            if len(b_tags) >= 3:
                start = b_tags[0].text.strip()
                end = b_tags[1].text.strip()

                # Додаємо нулі, щоб завжди було XX:XX
                if len(start.split(":")) == 2:
                    h, m = start.split(":")
                    start = f"{int(h):02d}:{int(m):02d}"

                if len(end.split(":")) == 2:
                    h, m = end.split(":")
                    end = f"{int(h):02d}:{int(m):02d}"

                periods.append({"start": start, "end": end})

        if periods:
            # Зберігаємо час оновлення в київському часі
            kyiv_now = get_kyiv_time()
            data = {
                "updated_at": kyiv_now.isoformat(),
                "periods": periods
            }
            with open(FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            print(f"Збережено {len(periods)} періодів у форматі HH:MM (оновлено: {kyiv_now.strftime('%d.%m.%Y %H:%M:%S')})")
        else:
            print("Періоди не знайдено")

    except Exception as e:
        print("Помилка:", e)
    finally:
        if driver:
            driver.quit()

if __name__ == "__main__":
    main()