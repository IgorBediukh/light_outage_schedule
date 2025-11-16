import os
import asyncio
import datetime as dt
import time
import traceback
from dotenv import load_dotenv

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

from telegram import Bot


load_dotenv()


TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")
URL = "https://energy-ua.info/cherga/2-2"
NOTICE_MINUTES = 10  # Попередження за 10 хв


if not TELEGRAM_TOKEN or not CHAT_ID:
    raise ValueError("TELEGRAM_TOKEN або CHAT_ID не знайдено! Перевір .env або Render")

bot = Bot(token=TELEGRAM_TOKEN)


def time_to_tuple(t: str):
    h, m = map(int, t.split(':'))
    return (h, m)

def add_minutes(h: int, m: int, add: int):
    total = h * 60 + m + add
    return (total // 60) % 24, total % 60

def format_duration(minutes: int):
    hours = minutes // 60
    mins = minutes % 60
    parts = []
    if hours: parts.append(f"{hours} год")
    if mins: parts.append(f"{mins} хв")
    return " ".join(parts) or "менше хвилини"

async def send(msg: str):
    try:
        await bot.send_message(chat_id=CHAT_ID, text=msg, parse_mode='Markdown')
        print(f"Telegram: {msg.replace('*', '').replace('`', '')}")
    except Exception as e:
        print(f"Telegram помилка: {e}")

def get_driver():
    options = Options()
    options.add_argument('--headless=new')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--disable-gpu')
    options.add_argument('--disable-blink-features=AutomationControlled')
    options.add_argument('--user-agent=Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36')

    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=options)

def scrape():
    driver = None
    try:
        driver = get_driver()
        driver.get(URL)
        time.sleep(4)

        container = driver.find_element(By.CLASS_NAME, "periods_items")
        spans = container.find_elements(By.TAG_NAME, "span")

        periods = {"start": [], "end": []}
        for span in spans:
            bolds = span.find_elements(By.TAG_NAME, "b")
            if len(bolds) >= 3:
                start = time_to_tuple(bolds[0].text)
                end = time_to_tuple(bolds[1].text)
                periods["start"].append(start)
                periods["end"].append(end)

        return periods

    except Exception as e:
        print(f"Помилка парсингу: {e}")
        traceback.print_exc()
        return None
    finally:
        if driver:
            driver.quit()


def print_periods(periods):
    if not periods or not periods["start"]:
        print("Періоди не знайдено.")
        return

    print(f"{'='*60}")
    print(f"ГРАФІК ВІДКЛЮЧЕНЬ (всього: {len(periods['start'])})")
    print(f"{'='*60}")
    for i, (s, e) in enumerate(zip(periods["start"], periods["end"]), 1):
        print(f"  Період {i}: {s[0]:02d}:{s[1]:02d} → {e[0]:02d}:{e[1]:02d}")
    print(f"{'='*60}")


async def main():
    await send("*Бот запущено!*\nМоніторинг черги 2.2\nПопередження: за 10 хв")

    while True:
        try:
            now = dt.datetime.now()
            future = add_minutes(now.hour, now.minute, NOTICE_MINUTES)

            print(f"\n[{now.strftime('%H:%M:%S')}] Перевірка на {future[0]:02d}:{future[1]:02d}")

            periods = scrape()

            if periods:
                print_periods(periods)


                if future in periods["start"]:
                    idx = periods["start"].index(future)
                    end_time = periods["end"][idx]
                    duration = (end_time[0] * 60 + end_time[1]) - (future[0] * 60 + future[1])

                    msg = (
                        f"⚠️УВАГА!⚠️\n"
                        f"Світло ❌ВИМКНЕТЬСЯ❌ через {NOTICE_MINUTES} хв!\n"
                        f"Час: `{future[0]:02d}:{future[1]:02d}`\n"
                        f"До: `{end_time[0]:02d}:{end_time[1]:02d}` ({format_duration(duration)})"
                    )
                    await send(msg)


                elif future in periods["end"]:
                    idx = periods["end"].index(future)
                    start_time = periods["start"][idx]
                    next_idx = (idx + 1) % len(periods["start"])
                    next_start = periods["start"][next_idx]
                    next_end = periods["end"][next_idx]

                    if next_start[0] >= future[0] or (next_start[0] <= 6 and future[0] >= 22):
                        next_msg = f"Наступне відключення: `{next_start[0]:02d}:{next_start[1]:02d}` → `{next_end[0]:02d}:{next_end[1]:02d}`"
                    else:
                        next_msg = "😊Сьогодні більше відключень немає😊"

                    msg = (
                        f"*Світло ✔️УВІМКНЕТЬСЯ✔️ через {NOTICE_MINUTES} хв!\n"
                        f"Час: `{future[0]:02d}:{future[1]:02d}`\n"
                        f"{next_msg}"
                    )
                    await send(msg)

                else:
                    print("Змін не буде")

            else:
                print("Не вдалося отримати графік")
                await send("Не вдалося отримати графік. Повторюю...")

        except Exception as e:
            print(f"Глобальна помилка: {e}")
            await send(f"Помилка бота: `{e}`")

        print("Очікування 10 хв...\n")
        await asyncio.sleep(600)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nБот зупинено користувачем.")