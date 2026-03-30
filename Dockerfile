FROM python:3.12-slim

# System dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    imagemagick \
    firefox-esr \
    wget \
    curl \
    git \
    golang-go \
    fonts-liberation \
    libnss3 \
    libatk1.0-0 \
    libatk-bridge2.0-0 \
    libcups2 \
    libxcomposite1 \
    libxrandr2 \
    libgbm1 \
    libasound2 \
    libpango-1.0-0 \
    libcairo2 \
    && rm -rf /var/lib/apt/lists/*

# Install geckodriver for Selenium
RUN wget -q "https://github.com/mozilla/geckodriver/releases/download/v0.35.0/geckodriver-v0.35.0-linux64.tar.gz" \
    && tar xzf geckodriver-v0.35.0-linux64.tar.gz -C /usr/local/bin/ \
    && rm geckodriver-v0.35.0-linux64.tar.gz

WORKDIR /app

# Clone official repo
RUN git clone https://github.com/FujiwaraChoki/MoneyPrinterV2.git .

# Install Python deps
RUN pip install --no-cache-dir -r requirements.txt
RUN pip install --no-cache-dir fastapi uvicorn python-multipart

# Copy our web wrapper
COPY api_server.py /app/api_server.py
COPY config.json /app/config.json

# Fix ImageMagick policy for MoviePy
RUN sed -i 's/rights="none" pattern="@\*"/rights="read|write" pattern="@*"/' /etc/ImageMagick-6/policy.xml 2>/dev/null || true

ENV PYTHONPATH=/app/src
ENV DISPLAY=:99

EXPOSE 8000

CMD ["uvicorn", "api_server:app", "--host", "0.0.0.0", "--port", "8000"]
