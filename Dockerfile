FROM python:3.14-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    unixodbc unixodbc-dev && \
    rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    curl ca-certificates libgssapi-krb5-2 && \
    curl -fsSL https://packages.microsoft.com/config/debian/13/packages-microsoft-prod.deb \
    -o /tmp/packages-microsoft-prod.deb && \
    dpkg -i /tmp/packages-microsoft-prod.deb && \
    apt-get update && \
    ACCEPT_EULA=Y apt-get install -y --no-install-recommends msodbcsql18 && \
    rm -f /tmp/packages-microsoft-prod.deb && \
    rm -rf /var/lib/apt/lists/*

ENV DB_DRIVER="{ODBC Driver 18 for SQL Server}"

RUN python -c "import pyodbc; assert 'ODBC Driver 18 for SQL Server' in pyodbc.drivers()"



COPY src ./src

EXPOSE 5000

CMD ["python", "-m", "flask", "--app", "src.app:app", "run", "--host=0.0.0.0", "--port=5000"]