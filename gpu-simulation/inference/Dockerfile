FROM nvidia/cuda:12.4.0-runtime-ubuntu22.04

RUN apt-get update && apt-get install -y python3 python3-pip && \
    pip3 install numpy torch --index-url https://download.pytorch.org/whl/cu124 && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY app.py .

ENV SLEEP_SEC=30
ENV INFER_DURATION=3
ENV MATRIX_DIM=2048

CMD ["python3", "app.py"]
