# Parquet 기반 T-GraphRAG 구축 가이드

## 🎯 목표

GitHub 스타일 샘플 데이터(Parquet) → T-GraphRAG → 3D 시각화 (Z축 = 시간)

---

## 📋 전체 프로세스

```
1. Parquet 스키마 설계 ✅
   ↓
2. GitHub 샘플 데이터 생성 (Parquet 파일)
   ↓
3. Parquet → T-GraphRAG 변환
   ↓
4. 백엔드 API 통합
   ↓
5. 3D 시각화 (Z축 = created_at)
```

---

## 🚀 빠른 시작

### Step 1: 환경 설정

```bash
# 1. 필요한 패키지 설치
pip install pyarrow pandas

# 2. 파일 구조 생성
mkdir -p data/parquet
mkdir -p data/tgraph
```

### Step 2: Parquet 샘플 데이터 생성

```bash
# parquet_schema_design.py 실행
python parquet_schema_design.py
```

**생성되는 파일 (data/parquet/):**
- `contributors.parquet` - 기여자 5명
- `issues.parquet` - 이슈 10개
- `pull_requests.parquet` - PR 8개
- `commits.parquet` - 커밋 ~30개
- `files.parquet` - 파일 8개
- `reviews.parquet` - 리뷰 ~15개
- `comments.parquet` - 코멘트 ~20개
- `commit_files.parquet` - 커밋-파일 관계
- `pr_issues.parquet` - PR-이슈 해결 관계

### Step 3: T-GraphRAG 변환

```bash
# parquet_to_tgraph.py 실행
python parquet_to_tgraph.py
```

**출력:**
- `data/tgraph/tgraph_data.json` - T-Graph 데이터 (nodes, edges, time_range)

**구조:**
```json
{
  "nodes": [
    {
      "id": "user_1",
      "type": "contributor",
      "label": "김철수",
      "created_at": "2023-01-01T00:00:00",
      "color": "#4CAF50",
      "size": 12,
      "metadata": {...}
    },
    {
      "id": "issue_1",
      "type": "issue",
      "label": "#1: 로그인 시 세션 만료...",
      "created_at": "2024-01-01T09:00:00",  // ⭐ Z축 시간
      "color": "#F44336",
      ...
    }
  ],
  "edges": [...],
  "time_range": {
    "start": "2023-01-01T00:00:00",
    "end": "2024-03-15T18:30:00"
  }
}
```

### Step 4: 백엔드 통합

**4-1. 파일 배치**

```
backend/
├── app/
│   ├── routers/
│   │   ├── graph.py (기존)
│   │   ├── parquet_loader.py (신규 추가) ⭐
│   │   └── ...
│   ├── utils/
│   │   ├── parquet_to_tgraph.py (이동) ⭐
│   │   └── parquet_schema_design.py (이동) ⭐
│   └── main.py
└── data/
    ├── parquet/ (Parquet 파일들)
    └── tgraph/ (변환된 JSON)
```

**4-2. main.py 수정**

```python
# backend/app/main.py

from app.routers import graph, webhook, simulation
from app.routers import parquet_loader  # 추가

# 라우터 등록
app.include_router(parquet_loader.router, prefix="/parquet", tags=["Parquet"])
```

**4-3. requirements.txt 업데이트**

```bash
# backend/requirements.txt에 추가
pyarrow>=14.0.0
pandas>=2.0.0
```

### Step 5: API 테스트

```bash
# 백엔드 서버 실행
cd backend
uvicorn app.main:app --reload --port 8000

# API 문서 확인
http://localhost:8000/docs

# Parquet 정보 확인
curl http://localhost:8000/parquet/parquet-info

# 샘플 데이터 조회
curl http://localhost:8000/parquet/sample-data
```

### Step 6: 프론트엔드 연동

**6-1. API 함수 추가**

```typescript
// frontend/src/utils/api.ts

/**
 * Parquet 기반 T-Graph 데이터 조회
 */
export async function fetchParquetGraphData(): Promise<TGraphData> {
  const response = await api.get('/parquet/sample-data');
  return response.data.data;
}

/**
 * Parquet 샘플 데이터 생성
 */
export async function generateParquetSample(): Promise<unknown> {
  const response = await api.post('/parquet/generate-sample');
  return response.data;
}
```

**6-2. App.tsx 수정**

```typescript
// frontend/src/App.tsx

import { fetchParquetGraphData } from './utils/api';

const loadData = useCallback(async () => {
  try {
    setIsLoading(true);
    
    // Parquet 기반 데이터 로드 ⭐
    const data = await fetchParquetGraphData();
    
    setGraphData(data);
    setError(null);
  } catch (err) {
    console.error('Failed to load parquet data:', err);
    setError('Parquet 데이터 로드 실패');
  } finally {
    setIsLoading(false);
  }
}, []);
```

**6-3. 프론트엔드 실행**

```bash
cd frontend
npm run dev
```

**6-4. 브라우저 확인**

```
http://localhost:5173
```

---

## 📊 데이터 구조 상세

### Parquet 테이블 구조

| 테이블 | 주요 컬럼 | 시간 필드 | 용도 |
|--------|-----------|-----------|------|
| `contributors` | user_id, username, name | - | 기여자 노드 |
| `issues` | issue_id, number, title | **created_at** ⭐ | 이슈 노드 (Z축) |
| `pull_requests` | pr_id, number, title | **created_at** ⭐ | PR 노드 (Z축) |
| `commits` | commit_id, message | **created_at** ⭐ | 커밋 노드 (Z축) |
| `files` | file_id, path | first_seen | 파일 노드 |
| `reviews` | review_id, pr_id | **created_at** ⭐ | 리뷰 엣지 |
| `comments` | comment_id, author_id | **created_at** ⭐ | 코멘트 엣지 |

### T-Graph 구조

**노드 타입:**
- 🟢 `contributor` - 기여자 (Z=0 고정)
- 🔴 `issue` - 이슈 (Z = created_at)
- 🔵 `pull_request` - PR (Z = created_at)
- 🟠 `commit` - 커밋 (Z = created_at)
- 🟣 `file` - 파일 (Z = first_seen)

**엣지 타입:**
- `CREATED` - 생성 관계 (기여자 → 이슈/PR/커밋)
- `REFERENCES` - 참조 관계 (PR → 이슈, 커밋 → PR)
- `REVIEWS` - 리뷰 관계 (기여자 → PR)
- `MODIFIES` - 수정 관계 (커밋 → 파일)
- `RESOLVES` - 해결 관계 (PR → 이슈)
- `COMMENTED` - 코멘트 관계 (기여자 → 이슈/PR)

### Z축 시간 매핑

```python
# frontend/src/components/Graph3D.tsx

function timeToZ(isoTime: string, baseTime: string): number {
  const time = new Date(isoTime).getTime();
  const base = new Date(baseTime).getTime();
  const TIME_SCALE = 0.001;  // 조정 가능
  
  return (time - base) * TIME_SCALE;
}

// 노드 생성 시
const nodes = data.nodes.map(node => ({
  ...node,
  // 기여자는 바닥에 고정
  fz: node.type === 'contributor' ? 0 : undefined,
  z: node.type === 'contributor' ? 0 : timeToZ(node.created_at, baseTime),
}));
```

---

## 🔍 시각화 결과

### 3D 그래프 구조

```
        Z축 (시간) ↑
                  │
    2024-03 ──────┼───── ○ PR#8 (최신)
                  │     /
    2024-02 ──────┼─── ○ 커밋 (중간)
                  │   /
    2024-01 ──────┼─ ○ 이슈#1 (과거)
                  │
    바닥 ──────────┼─ ○ ○ ○ 기여자들 (고정)
                  │
                  └───────────────→ X, Y (관계)
```

### 특징
1. **시간 흐름 가시화**: 위로 갈수록 최근 이벤트
2. **기여자 고정**: 바닥에 항상 표시
3. **관계 연결**: 엣지로 협업 관계 표현
4. **색상 구분**: 노드 타입별 다른 색상

---

## 🎨 커스터마이징

### 1. 시간 스케일 조정

```typescript
// Graph3D.tsx
const TIME_SCALE = 0.001;  // 값을 키우면 Z축 간격 넓어짐
```

### 2. 샘플 데이터 크기 조정

```python
# parquet_schema_design.py

# 이슈 개수 변경
self.issue_titles = [...더 많은 이슈...]  # 10개 → 50개

# PR 개수 변경
for i in range(8):  # 8 → 20으로 변경
```

### 3. 추가 노드 타입

```python
# parquet_to_tgraph.py

class NodeType(str, Enum):
    # 기존
    CONTRIBUTOR = "contributor"
    ISSUE = "issue"
    # ... 
    
    # 추가
    MILESTONE = "milestone"  # 마일스톤 노드 추가
    LABEL = "label"          # 라벨 노드 추가
```

---

## 🧪 테스트 시나리오

### 시나리오 1: 기본 시각화
```bash
# 1. 데이터 생성
python parquet_schema_design.py
python parquet_to_tgraph.py

# 2. 서버 실행 및 확인
# 브라우저에서 3D 그래프 확인
```

### 시나리오 2: 실시간 업데이트 (향후)
```bash
# 새 Parquet 파일 추가 → 증분 업데이트
# (향후 GitHub API 연동 시 구현)
```

---

## 📝 다음 단계

1. **GitHub API 연동** - 실제 레포지토리 데이터 수집
2. **Neo4j 연동** - 대규모 그래프 저장
3. **LLM 분석** - Concept 노드 자동 추출
4. **시간 필터링** - 특정 기간만 표시
5. **기여자 하이라이트** - 특정 사용자 활동 강조

---

## ❓ FAQ

**Q1: Parquet 대신 CSV를 사용할 수 있나요?**
A: 가능합니다. pandas로 CSV를 읽어서 동일한 변환 로직 적용하면 됩니다.

**Q2: Z축 시간이 너무 촘촘하게 보여요**
A: `TIME_SCALE` 값을 조정하세요 (0.001 → 0.01로 증가).

**Q3: 기존 더미 데이터와 병행 사용 가능한가요?**
A: 네, `/graph` (더미), `/parquet/sample-data` (Parquet) 둘 다 사용 가능합니다.

**Q4: 실제 GitHub 크롤링은 언제 구현하나요?**
A: 다음 단계! GitHub API로 실제 데이터 수집 → Parquet 저장 → T-Graph 생성

---

## 🎉 완료!

이제 Parquet 기반 T-GraphRAG가 완성되었습니다!

**확인 사항:**
- ✅ Parquet 파일 생성됨 (data/parquet/)
- ✅ T-Graph JSON 생성됨 (data/tgraph/tgraph_data.json)
- ✅ API 정상 작동 (http://localhost:8000/docs)
- ✅ 3D 시각화 확인 (http://localhost:5173)
- ✅ Z축이 시간을 나타냄 (위로 갈수록 최근)

다음은 실제 GitHub 레포지토리를 크롤링하는 단계로 넘어가면 됩니다! 🚀
