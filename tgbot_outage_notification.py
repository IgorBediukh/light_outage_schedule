import asyncio
import datetime as dt
import json
import os
from telegram import Bot
from dotenv import load_dotenv
import pytz

load_dotenv()

TOKEN = os.getenv("TELEGRAM_TOKEN")
CHAT_ID = int(os.getenv("CHAT_ID"))
NOTICE_MINUTES = 10
SCHEDULE_FILE = "schedule.json"

# Київська часова зона
KYIV_TZ = pytz.timezone('Europe/Kyiv')

bot = Bot(token=TOKEN)


# === ЗАВАНТАЖЕННЯ ГРАФІКУ З ФАЙЛУ ===
def load_schedule():
    if not os.path.exists(SCHEDULE_FILE):
        return None
    try:
        with open(SCHEDULE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return {
            "start": [tuple(map(int, p["start"].split(":"))) for p in
                      data["periods"]],
            "end": [tuple(map(int, p["end"].split(":"))) for p in
                    data["periods"]],
            "updated_at": data["updated_at"]
        }
    except Exception as e:
        print(f"Помилка читання файлу: {e}")
        return None


def get_kyiv_time():
    """Повертає поточний час за київським часом"""
    return dt.datetime.now(KYIV_TZ)


async def send(msg: str):
    try:
        await bot.send_message(chat_id=CHAT_ID, text=msg)
        print(f"Надіслано: {msg.splitlines()[0]}")
    except Exception as e:
        print(f"Telegram помилка: {e}")


def duration_text(start_tuple, end_tuple):
    start_minutes = start_tuple[0] * 60 + start_tuple[1]
    end_minutes = end_tuple[0] * 60 + end_tuple[1]

    total_minutes = end_minutes - start_minutes
    hours = total_minutes // 60
    minutes = total_minutes % 60

    if hours > 0 and minutes > 0:
        return f"{hours} год {minutes} хв"
    elif hours > 0:
        return f"{hours} год"
    else:
        return f"{minutes} хв"


async def main():
    current_schedule = None
    last_mtime = 0

    while True:
        now = get_kyiv_time()

        future = ((now.hour * 60 + now.minute + NOTICE_MINUTES) // 60) % 24, \
                 (now.hour * 60 + now.minute + NOTICE_MINUTES) % 60

        # Перевіряємо, чи змінився файл
        if os.path.exists(SCHEDULE_FILE):
            mtime = os.path.getmtime(SCHEDULE_FILE)
            if mtime != last_mtime:
                new_schedule = load_schedule()
                if new_schedule:
                    new_times = (
                    new_schedule.get("start"), new_schedule.get("end"))
                    current_times = (
                        (current_schedule.get("start"),
                         current_schedule.get("end"))
                        if current_schedule else (None, None)
                    )

                    periods_changed = new_times != current_times

                    if periods_changed:
                        date_str = new_schedule["updated_at"]
                        time = dt.datetime.fromisoformat(date_str)
                        # Конвертуємо в київський час, якщо потрібно
                        if time.tzinfo is None:
                            time = KYIV_TZ.localize(time)
                        else:
                            time = time.astimezone(KYIV_TZ)

                        await send(f"🔄Графік оновлено! - "
                                   f"{time.strftime('%d.%m.%Y %H:%M:%S')}🔄\n Більш "
                                   f"детально: https://energy-ua.info/cherga/2-2")

                    current_schedule = new_schedule
                last_mtime = mtime

        schedule = current_schedule or load_schedule()

        print(
            f"{now.strftime('%H:%M:%S')} → Перевірка на {future[0]:02d}:{future[1]:02d}",
            flush=True)

        if schedule:
            if future in schedule["start"]:
                idx = schedule["start"].index(future)
                end_time = schedule["end"][idx]

                await send(f"⚠️УВАГА!\n❌Світло вимкнеться через "
                           f"{NOTICE_MINUTES} хв!❌\n{future[0]:02d}:"
                           f"{future[1]:02d} - {end_time[0]:02d}:"
                           f"{end_time[1]:02d}\nБуде ВИМКНЕНЕ: "
                           f"{duration_text(future, end_time)}")

            elif future in schedule["end"]:
                idx = schedule["end"].index(future)
                next_idx = (idx + 1) % len(schedule["start"])
                next_start = schedule["start"][next_idx]
                next_end = schedule["end"][next_idx]

                now_kyiv = get_kyiv_time()
                now_minutes = now_kyiv.hour * 60 + now_kyiv.minute + NOTICE_MINUTES
                next_minutes = next_start[0] * 60 + next_start[1]

                if next_minutes > now_minutes:
                    next_text = (f"Буде УВІМКНЕНЕ:"
                                 f" {duration_text(future, next_start)}\n"
                                 f"Наступне відключення:"
                                 f" {next_start[0]:02d}:"
                                 f"{next_start[1]:02d} - {next_end[0]:02d}:"
                                 f"{next_end[1]:02d}")
                else:
                    next_text = "😎Сьогодні більше відключень не буде😎"

                await send(
                    f"✅Світло УВІМКНЕТЬСЯ через {NOTICE_MINUTES} хв!✅\n"
                    f"{future[0]:02d}:{future[1]:02d}\n\n"
                    f"{next_text}"
                )

        await asyncio.sleep(60)


if __name__ == "__main__":
    asyncio.run(main())