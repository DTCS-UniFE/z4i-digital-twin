FROM python:3.13-alpine

ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# Imposta la timezone corretta
RUN apk add --no-cache tzdata \
    && ln -sf /usr/share/zoneinfo/Europe/Rome /etc/localtime

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt \
# Generate OPCUA client certs in current dir
    && apk add --no-cache openssl \
    && openssl req -x509 -newkey rsa:2048 -keyout client-key.pem -out client-cert.pem -days 365 -nodes -subj "/CN=MyOpcUaClient" \
    && openssl rsa -in client-key.pem -outform der -out prikey.der \
    && openssl x509 -in client-cert.pem -outform der -out public-cert.der \
    && rm ./*.pem

COPY *.py .

CMD ["python", "DMG.py"]
