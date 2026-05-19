FROM python:3.13-slim

WORKDIR /app

# Install SSH client for shutdown commands
RUN apt-get update && \
    apt-get install -y --no-install-recommends openssh-client iputils-ping && \
    rm -rf /var/lib/apt/lists/*

# Copy requirements and install deps
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY app/ ./app/
COPY configs/ ./configs/

# Create SSH key directory
RUN mkdir -p /etc/network-manager/ssh && chmod 700 /etc/network-manager/ssh

EXPOSE 8000

CMD ["python", "-m", "app.main"]
