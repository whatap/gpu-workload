"""
Classic ML 시뮬레이션 (Intermittent)
- 간헐적인 추론 요청 패턴 생성
- 긴 대기 후 짧은 추론 연산 수행 (스파이크 패턴)
"""

import os
import time
import torch

SLEEP_SEC = float(os.environ.get("SLEEP_SEC", "30"))
INFER_DURATION = float(os.environ.get("INFER_DURATION", "3"))
MATRIX_DIM = int(os.environ.get("MATRIX_DIM", "2048"))

device = torch.device("cuda")


def inference_burst(dim: int, duration: float):
    """짧은 시간 동안 집중적인 추론 연산 수행"""
    start = time.time()
    while time.time() - start < duration:
        a = torch.randn(dim, dim, device=device, dtype=torch.float16)
        b = torch.randn(dim, dim, device=device, dtype=torch.float16)
        _ = torch.matmul(a, b)
    torch.cuda.synchronize()


def main():
    print(f"[Classic ML] Starting - sleep: {SLEEP_SEC}s, infer: {INFER_DURATION}s")

    # CUDA context 초기화 및 소규모 텐서 할당
    warmup = torch.randn(1024, 1024, device=device, dtype=torch.float32)
    print(f"[Classic ML] CUDA context initialized")

    step = 0
    while True:
        print(f"[Classic ML] Step {step} - idle (waiting for inference request)...")
        time.sleep(SLEEP_SEC)

        print(f"[Classic ML] Step {step} - inference burst for {INFER_DURATION}s")
        inference_burst(MATRIX_DIM, INFER_DURATION)

        step += 1


if __name__ == "__main__":
    main()
