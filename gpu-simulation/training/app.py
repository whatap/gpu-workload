"""
Embedding 시뮬레이션 (Compute Bound)
- SM 활용률을 높게 유지하면서 중간 수준의 VRAM 사용
- 연속적인 대규모 행렬 곱셈으로 높은 GPU Utilization 생성
"""

import os
import time
import torch

MATRIX_SIZE = int(os.environ.get("MATRIX_SIZE", "8192"))
COMPUTE_INTERVAL = float(os.environ.get("COMPUTE_INTERVAL", "0.5"))
VRAM_ALLOC_GB = float(os.environ.get("VRAM_ALLOC_GB", "8"))

device = torch.device("cuda")


def allocate_vram(gb: float) -> list[torch.Tensor]:
    """임베딩 테이블 시뮬레이션을 위한 중간 크기 VRAM 할당"""
    tensors = []
    chunk_gb = 1.0
    num_chunks = int(gb / chunk_gb)
    elements = int(chunk_gb * (1024 ** 3) / 4)

    for i in range(num_chunks):
        t = torch.randn(elements, device=device, dtype=torch.float32)
        tensors.append(t)

    allocated = torch.cuda.memory_allocated(device) / (1024 ** 3)
    print(f"[Embedding] VRAM allocated: {allocated:.2f} GB")
    return tensors


def compute_loop(dim: int):
    """높은 SM 활용률을 위한 연속 행렬 곱셈"""
    a = torch.randn(dim, dim, device=device, dtype=torch.float16)
    b = torch.randn(dim, dim, device=device, dtype=torch.float16)
    for _ in range(10):
        c = torch.matmul(a, b)
        a = c
    torch.cuda.synchronize()


def main():
    print(f"[Embedding] Starting - matrix: {MATRIX_SIZE}, interval: {COMPUTE_INTERVAL}s")

    tables = allocate_vram(VRAM_ALLOC_GB)

    step = 0
    while True:
        compute_loop(MATRIX_SIZE)
        step += 1
        if step % 20 == 0:
            print(f"[Embedding] Step {step}, compute cycle complete")
        time.sleep(COMPUTE_INTERVAL)


if __name__ == "__main__":
    main()
