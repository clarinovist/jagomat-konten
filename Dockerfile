FROM python:3.14-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 KONTEN_HOST=0.0.0.0 KONTEN_DATA=/data
RUN useradd --system --uid 10026 --no-create-home konten && install -d -o konten -m 700 /data
WORKDIR /app
COPY server.py kelola.py ./
COPY konten ./konten
COPY statis ./statis
USER konten
EXPOSE 8790
CMD ["python3", "server.py"]
