FROM python:3.13-alpine

ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# Imposta la timezone corretta
RUN apk add --no-cache tzdata \
    && ln -sf /usr/share/zoneinfo/Europe/Rome /etc/localtime

WORKDIR /app

RUN apk add --no-cache openssl

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt \
# Generate certs for OPCUA server
    && mkdir certs \
    && cd certs \
    && openssl req -x509 -newkey rsa:2048 -keyout server-key.pem -out server-cert.pem -days 365 -nodes -subj "/CN=MyOpcUaServer" \
    && openssl x509 -in server-cert.pem -outform der -out server-cert.der \
    && openssl rsa -in server-key.pem -outform der -out server-key.der \
    && rm ./*.pem

COPY opcua_server.py .

CMD ["python", "opcua_server.py"]
