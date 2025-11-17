FROM python:3.13-slim

# Встановлюємо системні залежності + Chrome
RUN apt-get update && \
    apt-get install -y \
    wget gnupg unzip xvfb \
    libnss3 libatk1.0-0 libatk-bridge2.0-0 \
    libcups2 libdbus-1-3 libdrm2 libgbm1 \
    libxkbcommon0 libxcomposite1 libxdamage1 \
    libxfixes3 libxrandr2 libasound2 libatspi2.0-0 \
    libxss1 fonts-liberation ca-certificates && \
    rm -rf /var/lib/apt/lists/*

# Встановлюємо Google Chrome
RUN wget -q -O - https://dl.google.com/linux/linux_signing_key.pub | apt-key add - && \
    echo "deb [arch=amd64] http://dl.google.com/linux/chrome/deb/ stable main" > /etc/apt/sources.list.d/google-chrome.list && \
    apt-get update && \
    apt-get install -y google-chrome-stable && \
    rm -rf /var/lib/apt/lists/*

# Встановлюємо chromedriver (сумісний з Chrome)
RUN CHROME_MAJOR=$(google-chrome --version | grep -oE '[0-9]+' | head -1) && \
    DRIVER_VERSION=$(wget -qO- "https://chromedriver.storage.googleapis.com/LATEST_RELEASE_${CHROME_MAJOR}" | head -n1) && \
    wget -O /tmp/chromedriver.zip "https://chromedriver.storage.googleapis.com/${DRIVER_VERSION}/chromedriver_linux64.zip" && \
    unzip /tmp/chromedriver.zip -d /usr/local/bin/ && \
    chmod +x /usr/local/bin/chromedriver && \
    rm /tmp/chromedriver.zip

# Перевірка версій (для логів)
RUN echo "Chrome:" && google-chrome --version && \
    echo "Chromedriver:" && chromedriver --version

# Робоча директорія
WORKDIR /app

# Копіюємо код
COPY . .

# Встановлюємо Python-залежності
RUN pip install --no-cache-dir -r requirements.txt

# Запуск
CMD ["python", "main.py"]