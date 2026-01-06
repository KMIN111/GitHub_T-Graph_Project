<<<<<<< HEAD
# GitHub_T-Graph_Project
GitHub T-Graph 협업 분석 프로젝트
=======
# GitHub T-Graph Analyzer

> GitHub 협업 데이터를 시간 기반 3D 그래프로 시각화하는 프로젝트

## 🎯 목적

GitHub의 파편화된 협업 데이터(이슈, PR, 커밋)를 **T-Graph(Temporal Graph)**로 시각화하여 의사결정 맥락을 빠르게 파악

### 핵심 개념

| 개념 | 설명 |
|------|------|
| **T-Graph** | 시간 축을 포함한 3D 그래프. Z축이 시간을 나타냄 |
| **Webhook** | GitHub 이벤트를 실시간으로 수신하는 푸시 방식 |
| **증분 업데이트** | 변경분만 추가하여 전체 재구성 불필요 |
| **FastAPI** | 비동기 처리로 동시 Webhook 처리 |

## 📐 T-Graph 구조

```
     시간축 (Z) ↑
               │   t3: PR 머지
               │      ○────────○ 
               │     /          \
               │   t2: 코드 리뷰  ○ 코멘트
               │      ○
               │     /
               │   t1: 이슈 생성
               │      ○────○ 기여자
               └──────────────────→ 관계축 (X, Y)
```

### 노드 타입

| 타입 | 색상 | 설명 |
|------|------|------|
| 기여자 (Contributor) | 🟢 초록 | 프로젝트 참여자 |
| 이슈 (Issue) | 🔴 빨강 | 문제/기능 요청 |
| PR (Pull Request) | 🔵 파랑 | 코드 변경 요청 |
| 커밋 (Commit) | 🟠 주황 | 코드 변경 단위 |
| 파일 (File) | 🟣 보라 | 수정된 파일 |

### 엣지 타입

- `CREATED`: 생성 관계 (기여자 → 이슈/PR/커밋)
- `REFERENCES`: 참조 관계 (PR → 이슈)
- `REVIEWS`: 리뷰 관계 (기여자 → PR)
- `MODIFIES`: 수정 관계 (커밋 → 파일)
- `RESOLVES`: 해결 관계 (PR → 이슈)

## 🚀 시작하기

### 사전 요구사항

- Python 3.11+
- Node.js 18+
- npm 또는 yarn

### 백엔드 설정

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

API 문서: http://localhost:8000/docs

### 프론트엔드 설정

```bash
cd frontend
npm install
npm run dev
```

브라우저: http://localhost:5173

## 📁 프로젝트 구조

```
github-tgraph-analyzer/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI 앱
│   │   ├── models/
│   │   │   └── graph_models.py  # T-Graph 데이터 모델
│   │   ├── routers/
│   │   │   ├── graph.py         # 그래프 API
│   │   │   ├── webhook.py       # Webhook 시뮬레이션
│   │   │   └── simulation.py    # 시연용 시뮬레이션
│   │   ├── services/
│   │   │   └── graph_service.py # 그래프 로직 (증분 업데이트)
│   │   └── data/
│   │       └── dummy_generator.py # 더미 데이터 생성
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── App.tsx              # 메인 앱
│   │   ├── components/
│   │   │   ├── Graph3D.tsx      # 3D 시각화
│   │   │   └── ControlPanel.tsx # 컨트롤 패널
│   │   ├── utils/
│   │   │   └── api.ts           # API 클라이언트
│   │   └── types/
│   │       └── graph.ts         # TypeScript 타입
│   └── package.json
│
└── docs/                         # 개념 설명 문서
```

## 🎮 시연 시나리오

### 1️⃣ T-Graph 기본 개념 (3분)

1. 브라우저에서 http://localhost:5173 접속
2. 초기 그래프 구조 설명
   - 바닥의 초록 노드: 기여자
   - 위로 올라갈수록 최근 이벤트
   - 연결선: 관계

### 2️⃣ 데이터 규모 확장 (2분)

1. 우측 패널에서 "중규모" 버튼 클릭
2. 노드가 많아진 그래프 확인
3. 복잡한 프로젝트에서의 활용 가능성 설명

### 3️⃣ 증분 업데이트 시연 (5분)

1. "빠른 데모 실행" 버튼 클릭
2. 새 노드가 추가되는 것 관찰
3. **핵심 포인트**: 기존 그래프가 유지되면서 새 노드만 추가됨

### 4️⃣ 수동 시뮬레이션

1. 기여자 선택
2. 이슈 제목 입력 → "이슈 생성" 클릭
3. 그래프에 새 이슈 노드 나타남

## 🔧 API 엔드포인트

### 그래프 API

| 엔드포인트 | 설명 |
|-----------|------|
| `GET /graph` | 전체 그래프 데이터 |
| `GET /graph/stats` | 그래프 통계 |
| `POST /graph/switch?size=small\|medium` | 데이터 규모 전환 |
| `GET /graph/stream` | SSE 실시간 업데이트 |

### 시뮬레이션 API

| 엔드포인트 | 설명 |
|-----------|------|
| `POST /simulation/issue` | 새 이슈 생성 |
| `POST /simulation/commit` | 새 커밋 생성 |
| `POST /simulation/scenario/quick-demo` | 빠른 데모 |
| `POST /simulation/reset` | 그래프 초기화 |

### Webhook API

| 엔드포인트 | 설명 |
|-----------|------|
| `POST /webhook/github` | GitHub Webhook 수신 (시뮬레이션) |
| `GET /webhook/info` | Webhook 구조 설명 |

## 📚 핵심 개념 설명

### T-Graph (Temporal Graph)

시간 개념을 포함한 그래프 구조

**시간 모델링 방식**:

1. **엣지 속성 방식**: 엣지에 timestamp 추가 (구현 간단)
2. **이벤트 노드 방식** ⭐: 이벤트 자체를 노드로 (증분 업데이트에 최적)
3. **버전 관리 방식**: 상태 변경마다 새 노드 (완전 복구 가능)

### 증분 업데이트 (Incremental Update)

```
전체 갱신 방식:          증분 방식:
1. 변경 감지              1. Webhook으로 변경분 수신
2. 전체 데이터 조회        2. 새 노드/엣지만 추가
3. 그래프 재구성          3. 기존 구조 유지
4. 전체 렌더링            4. 부분 렌더링

❌ 느림, 깜빡임           ⭕ 빠름, 부드러움
```

### FastAPI 비동기 처리

```python
# 동기 방식 (Flask)
@app.route('/webhook')
def handle_webhook():
    process_data()  # 블로킹
    return 'ok'

# 비동기 방식 (FastAPI)
@app.post('/webhook')
async def handle_webhook():
    await process_data()  # 논블로킹
    return {'status': 'ok'}
```

## 🔮 확장 가능성

- [ ] 실제 GitHub API 연동
- [ ] Neo4j 데이터베이스 연동
- [ ] LLM으로 Concept 노드 자동 추출
- [ ] 시간 범위 필터링
- [ ] 기여자별 활동 하이라이트

## 📄 라이선스

MIT

## 👥 기여자

프로젝트 제작자
>>>>>>> 74b98ef (setting)
