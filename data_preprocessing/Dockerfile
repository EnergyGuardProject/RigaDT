FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 TZ=Europe/Riga
RUN apt-get update && apt-get install -y --no-install-recommends tzdata \
    && rm -rf /var/lib/apt/lists/*

# The code lives in /app/data_preprocessing; the published files in /app/data
# (a volume), which is where the code looks for them.
WORKDIR /app/data_preprocessing

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["python", "scheduler.py"]
