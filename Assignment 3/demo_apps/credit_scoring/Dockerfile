FROM python:3.12-slim
WORKDIR /srv/creditpilot
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app/ app/
COPY settings/ settings/
USER 10001
CMD ["uvicorn", "app.main:api", "--host", "0.0.0.0", "--port", "8080"]
