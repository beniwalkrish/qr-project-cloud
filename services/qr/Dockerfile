FROM python:3.11-slim
WORKDIR /app
ENV PYTHONPATH=/app
COPY services/qr/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt
COPY services/qr/app.py /app/services/qr/app.py
EXPOSE 8001
CMD ["uvicorn", "services.qr.app:app", "--host", "0.0.0.0", "--port", "8001"]
