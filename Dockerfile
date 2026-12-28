FROM python:3.12-slim
ARG INSTALL_DEV=false
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN if [ "$INSTALL_DEV" = "true" ]; then pip install --no-cache-dir pytest==8.3.5 httpx==0.28.1; fi
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
