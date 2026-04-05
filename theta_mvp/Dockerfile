FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY theta ./theta
COPY theta_mvp ./theta_mvp

RUN pip install --no-cache-dir ./theta ./theta_mvp

EXPOSE 8000

CMD ["uvicorn", "theta_mvp.api.server:app", "--host", "0.0.0.0", "--port", "8000"]
