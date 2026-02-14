FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY bot/ bot/

RUN useradd -r -u 1000 botuser && chown -R botuser /app
USER botuser

CMD ["python", "-m", "bot.main"]
