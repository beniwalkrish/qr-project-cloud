FROM python:3.11-slim
WORKDIR /app
ENV PYTHONPATH=/app
COPY services/checkin/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt
COPY services/checkin/app.py /app/services/checkin/app.py
EXPOSE 8002
CMD ["uvicorn", "services.checkin.app:app", "--host", "0.0.0.0", "--port", "8002"]
