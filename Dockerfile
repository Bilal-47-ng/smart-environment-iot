
FROM python:3.12-slim

# Repertoire de travail
WORKDIR /app

# Installation des dependances Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copie du code source
COPY gateway/ ./gateway/
COPY simulators/ ./simulators/

# Execution par defaut du Gateway
CMD ["python", "-u", "gateway/gateway.py"]
