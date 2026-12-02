FROM python:3.11-slim
WORKDIR /app
ENV PYTHONPATH=/app
COPY services/report/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt
COPY services/report/app.py /app/services/report/app.py
EXPOSE 8003
CMD ["uvicorn", "services.report.app:app", "--host", "0.0.0.0", "--port", "8003"]
