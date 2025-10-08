FROM python:3.13-alpine

ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# Imposta la timezone corretta
RUN apk add --no-cache tzdata \
    && ln -sf /usr/share/zoneinfo/Europe/Rome /etc/localtime

WORKDIR /tests

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY test_endpoints.py .

CMD ["pytest", \
     "--quiet", \
     "--tb=line", \
     "--capture=no", \
     "test_endpoints.py"]
