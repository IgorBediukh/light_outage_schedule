FROM python:3.11-slim
# ====== 1.Local time ======
RUN apt-get update && apt-get install -y tzdata && rm -rf /var/lib/apt/lists/*

# Встановлюємо часову зону Київ
ENV TZ=Europe/Kyiv
RUN ln -snf /usr/share/zoneinfo/Europe/Kyiv /etc/localtime && \
    echo "Europe/Kyiv" > /etc/timezone

# ====== 1. System deps ======
RUN apt-get update && apt-get install -y --no-install-recommends \
    wget gnupg ca-certificates curl unzip lsb-release jq \
    libnss3 libxss1 libasound2 libatk1.0-0 libatk-bridge2.0-0 \
    libgtk-3-0 libgbm1 libxcomposite1 libxdamage1 libxrandr2 \
    libcups2 fonts-liberation && \
    rm -rf /var/lib/apt/lists/*

# ====== 2. Add Google Chrome repo ======
RUN wget -q -O - https://dl.google.com/linux/linux_signing_key.pub \
    | gpg --dearmor -o /usr/share/keyrings/google-chrome.gpg && \
    echo "deb [arch=amd64 signed-by=/usr/share/keyrings/google-chrome.gpg] \
    https://dl.google.com/linux/chrome/deb/ stable main" \
    > /etc/apt/sources.list.d/google-chrome.list

# ====== 3. Install Chrome ======
RUN apt-get update && apt-get install -y google-chrome-stable && \
    rm -rf /var/lib/apt/lists/*

# ====== 4. Install matching ChromeDriver ======
RUN CHROME_VERSION=$(google-chrome --version | awk '{print $3}') && \
    echo "Detected Chrome version: $CHROME_VERSION" && \
    wget -q https://googlechromelabs.github.io/chrome-for-testing/known-good-versions-with-downloads.json \
        -O /tmp/versions.json && \
    CHROMEDRIVER_URL=$(jq -r --arg ver "$CHROME_VERSION" '.versions[] | select(.version == $ver) | .downloads.chromedriver[] | select(.platform == "linux64") | .url' /tmp/versions.json) && \
    echo "Downloading ChromeDriver from: $CHROMEDRIVER_URL" && \
    wget -O /tmp/chromedriver.zip "$CHROMEDRIVER_URL" && \
    unzip /tmp/chromedriver.zip -d /tmp/chromedriver && \
    mv /tmp/chromedriver/chromedriver-linux64/chromedriver /usr/local/bin/chromedriver && \
    chmod +x /usr/local/bin/chromedriver && \
    rm -rf /tmp/chromedriver /tmp/chromedriver.zip /tmp/versions.json && \
    chromedriver --version

# ====== 5. Python application ======
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY parser_energy_ua.py .
COPY tgbot_outage_notification.py .
COPY start.sh .
RUN chmod +x start.sh

CMD ["./start.sh"]
