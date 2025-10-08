FROM python:3.13-alpine

ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# Imposta la timezone corretta
RUN apk add --no-cache tzdata \
    && ln -sf /usr/share/zoneinfo/Europe/Rome /etc/localtime

WORKDIR /adt

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY . ./app/

# Sposta il database nella cartella corretta
RUN mv ./app/instance ./instance

COPY run.py .

CMD ["python", "run.py"]
