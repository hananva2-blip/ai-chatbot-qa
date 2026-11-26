FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /suite
COPY tests/requirements.txt .
RUN apt-get update && apt-get upgrade -y && rm -rf /var/lib/apt/lists/* \
 && pip install --no-cache-dir -r requirements.txt
COPY pytest.ini .
COPY tests tests
# The store data is the test oracle: the judge and the leak checks read it from the app
COPY app/store.py app/store.py
CMD ["pytest"]
