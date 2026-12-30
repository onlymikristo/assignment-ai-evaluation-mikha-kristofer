FROM python:3.11-slim

WORKDIR /app

# Copy requirements terlebih dahulu agar Docker layer caching optimal
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy seluruh source code dan data aplikasi ke dalam container
COPY . .

# Expose port FastAPI
EXPOSE 8000

# Jalankan aplikasi FastAPI menggunakan uvicorn
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
