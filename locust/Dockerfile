FROM python:3.12-slim

WORKDIR /locust

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY locustfile.py ./locustfile.py

ENV LOCUST_HEADLESS=true

CMD ["locust", "-f", "/locust/locustfile.py"]
