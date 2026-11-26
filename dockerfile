FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
USER 1001
EXPOSE 8001
CMD ["python", "main.py"]