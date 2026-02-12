FROM nvidia/cuda:12.4.0-runtime-ubuntu22.04

RUN apt-get update && apt-get install -y python3 python3-pip && \
    pip3 install numpy torch --index-url https://download.pytorch.org/whl/cu124 && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY app.py .

ENV MATRIX_SIZE=8192
ENV COMPUTE_INTERVAL=0.5
ENV VRAM_ALLOC_GB=8

CMD ["python3", "app.py"]
