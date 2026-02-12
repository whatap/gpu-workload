토스(Toss) 미팅 및 내부 시연을 위한 **[애플리케이션 타입별 GPU 모니터링]** 환경 구축 PRD(제품 요구사항 정의서)

이 프로젝트의 핵심은 **"실제 워크로드와 유사한 자원 사용 패턴(Memory Bound vs Compute Bound)을 생성하고, 쿠버네티스 라벨을 통해 이를 시각화하는 것"**입니다.

---

# 1. PRD: GPU 워크로드 시뮬레이션 및 모니터링 환경 구축

## 1.1 개요 (Overview)

* **프로젝트명:** K8s GPU Workload Simulation for WhaTap Demo
* **목표:** 다양한 AI 애플리케이션(LLM Serving, Training, Inference)의 GPU 사용 패턴을 쿠버네티스 Label(`project`)을 통해 와탭 대시보드에서 그룹핑된 데이터를 실시간으로 시각화한다. LLM Serving은 실제 ollama 서비스로 운영하고, Training과 Inference는 시뮬레이션 컨테이너로 배포한다.
* **타겟 독자:** 토스(Toss) ML 인프라 서포트 팀 및 경영진
* **핵심 가치:**
  - **비용 효율성 시각화:** GPU 장비를 얼마나 잘 활용하고 있는지 한눈에 파악 (토스 경영진의 핵심 관심사)
  - **워크로드 특성 파악:** 애플리케이션 유형별 GPU 사용 패턴(Memory Bound / Compute Bound / Intermittent Inference) 분류
  - **통합 모니터링:** 파편화된 오픈소스(DCGM + Prometheus + Grafana) 대비 단일 플랫폼의 이점 시연
  - **인벤토리 관리:** 데이터센터 분산 환경에서 GPU 자산의 체계적 관리

## 1.2 배경 (Background) — 토스 미팅 핵심 인사이트

토스는 현재 DCGM 기반 Prometheus + Thanos + Grafana로 GPU 모니터링 중이며, 다음과 같은 Pain Point를 가지고 있다:

1. **모니터링 파편화:** 커스텀 익스포터 + ML 플랫폼 + Grafana 등 여러 도구에 분산
2. **느린 조회:** Prometheus 기반 메트릭 조회 속도 이슈
3. **데이터센터 분산:** 3개 데이터센터에 걸친 GPU 관리의 복잡성
4. **비용/활용도 근거 부족:** 경영진 의사결정을 위한 GPU 활용도 데이터 부족
5. **MIG 운영 이슈:** MIG 적용 시 GPU Operator 장애 빈번, 프로파일 가시성 부족

## 1.3 하드웨어 구성 (Hardware Layout)

A100 GPU 8장을 다음과 같이 구성한다:

| GPU 장수 | 구성 방식 | MIG 인스턴스 수 | 용도 |
|----------|----------|----------------|------|
| 1장 | Physical (MIG 미적용) | 1 | Training (Compute Bound) |
| 3장 | 1g.5gb 슬라이싱 (7분할) | 21 | Inference (Intermittent) |
| 4장 | 7g.40gb (통 MIG) | 4 | LLM Serving — ollama (Memory Bound) |
| **합계 8장** | | **26 인스턴스** | |

## 1.4 요구사항 (Requirements)

### 1.4.1 워크로드 구성

3가지 타입의 애플리케이션으로 구성한다. LLM Serving은 실제 ollama 서비스를 사용하고, 나머지 2개(Training, Inference)는 시뮬레이션한다:

| 타입 | 배포 방식 | GPU 패턴 | VRAM 사용 | 연산 특성 | 자원 할당 | Replicas |
|------|-----------|----------|-----------|-----------|-----------|----------|
| **LLM Serving** | 실서비스 (ollama-deepseek-33b) | Memory Bound | 높음 (70-90%) | 지속적 연산, 배치 추론 | `7g.40gb` × 4 | 4 |
| **Training** | 시뮬레이션 | Compute Bound | 중간 (30-50%) | 높은 SM 활용률 | Physical GPU × 1 | 1 |
| **Inference** | 시뮬레이션 | Intermittent | 낮음 (10-20%) | 간헐적 추론 요청 | `1g.5gb` × 21 | 21 |

### 1.4.2 쿠버네티스 네임스페이스 및 라벨링

* 모든 워크로드는 `gpu` 네임스페이스에 배포한다.
* 모든 파드는 `project` 라벨을 필수로 가져야 한다. (ollama 실서비스의 `project: llm` 라벨과 동일한 키 사용)
* 추가 라벨: `team`, `datacenter`, `cost_center` (토스의 부서별/데이터센터별 그룹핑 니즈 반영)

### 1.4.3 MIG 자원 할당

* A100 MIG 프로파일을 워크로드 특성에 맞게 할당:
  - LLM Serving (ollama) → `7g.40gb` (대용량 메모리 필요) — 4장
  - Training → Physical GPU (MIG 미적용, 전체 GPU 활용) — 1장
  - Inference → `1g.5gb` (최소 자원, 간헐적 사용) — 21개 인스턴스 (3장 × 7분할)

### 1.4.4 모니터링 연계

* 와탭 GPU 모니터링 대시보드에서 `project` 기준 Group By 시각화
* GPU Utilization 트렌드 (일간/주간/월간) 확인 가능
* 리소스 관계도: 노드 → 디바이스 → MIG → 파드 연결 시각화

## 1.5 성공 지표 (Success Metrics)

1. 와탭 대시보드에서 `project`로 Group By 시 3개 그룹이 명확히 분리 (`llm`, `training`, `inference`)
2. LLM 그룹 (4 pods, ollama): 메모리 사용률 70% 이상, GPU Utilization 지속적
3. Training 그룹 (1 pod): SM Active 높음, Compute 위주 패턴
4. Inference 그룹 (21 pods): 간헐적 스파이크 패턴, 대부분 Idle/Ineffective
5. GPU 활용 현황 맵에서 Effective / Ineffective / Idle 상태가 워크로드별로 구분

---

# 2. 디렉토리 구조 (Directory Structure)

```text
gpu-simulation/
├── training/
│   ├── Dockerfile
│   └── app.py          # 행렬 연산(Compute Bound) 시뮬레이션
├── inference/
│   ├── Dockerfile
│   └── app.py          # 간헐적 추론 시뮬레이션
└── k8s-manifests/
    ├── 1-training-deployment.yaml  # Physical GPU × 1 replica
    └── 2-inference-deployment.yaml  # 1g.5gb × 21 replicas
```

> **참고:** LLM Serving은 별도의 ollama-deepseek-33b Deployment로 이미 운영 중이므로 시뮬레이션 대상에서 제외한다.

---

# 3. 워크로드 상세 설계

## 3.1 LLM Serving (Memory Bound) — 7g.40gb × 4 (실서비스)

* **배포:** `ollama-deepseek-33b` Deployment (namespace: gpu)
* **이미지:** `ollama/ollama:latest`
* **모델:** DeepSeek 33B
* **동작:** ollama 서버가 DeepSeek 33B 모델을 VRAM에 로드하여 실제 추론 서빙
* **자원:** `nvidia.com/mig-7g.40gb: 1` × 4 replicas
* **서비스:** NodePort 31434 → 11434

## 3.2 Training (Compute Bound) — Physical GPU × 1 (시뮬레이션)

* **목표:** SM 활용률을 높게 유지하면서 중간 수준의 VRAM 사용
* **동작:**
  1. 중간 크기 텐서 할당
  2. 연속적인 대규모 행렬 곱셈 수행 (높은 GPU Utilization)
  3. 짧은 간격으로 반복
* **환경변수:** `MATRIX_SIZE` (행렬 크기), `COMPUTE_INTERVAL` (연산 간격)

## 3.3 Inference (Intermittent) — 1g.5gb × 21 (시뮬레이션)

* **목표:** 간헐적인 추론 요청 패턴 생성
* **동작:**
  1. 소규모 텐서 할당
  2. 긴 대기 후 짧은 추론 연산 수행 (스파이크 패턴)
  3. 반복
* **환경변수:** `SLEEP_SEC` (대기 시간), `INFER_DURATION` (추론 시간)
