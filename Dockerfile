FROM python:3.12-slim
WORKDIR /app
COPY paper.py winstats.py markets.py strategies.py feed.py bot.py dashboard.html manifest.webmanifest icon-192.png icon-512.png sw.js offline.html ./
RUN mkdir /data && chown 10001:10001 /data
USER 10001:10001
ENV BOT_BIND=0.0.0.0 BOT_DB=/data/aurum_signals.sqlite3 PYTHONUNBUFFERED=1
CMD ["python", "bot.py"]
