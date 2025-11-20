#!/bin/bash

echo "🚀 Запуск системи моніторингу відключень світла..."

# Функція для запуску парсера кожні 30 хвилин
run_parser() {
    while true; do
        echo "⚡ Запуск парсера о $(date '+%H:%M:%S')"
        python parser_energy_ua.py

        echo "⏳ Очікування до найближчої 00 або 30 хвилини..."

        # поточні хвилини та секунди
        MIN=$(date +%M)
        SEC=$(date +%S)

        # рахуємо скільки чекати
        if [ "$MIN" -lt 30 ]; then
            # до 30 хвилини
            WAIT=$(( (30 - MIN) * 60 - SEC ))
        else
            # до 00 наступної години
            WAIT=$(( (60 - MIN) * 60 - SEC ))
        fi

        sleep $WAIT
    done
}

# Функція для запуску бота
run_bot() {
    echo "🤖 Запуск Telegram бота..."
    python tgbot_outage_notification.py
}

# Запускаємо парсер в фоні
run_parser &

# Чекаємо 15 секунд щоб парсер встиг завантажити графік
sleep 15

# Запускаємо бота на передньому плані
run_bot