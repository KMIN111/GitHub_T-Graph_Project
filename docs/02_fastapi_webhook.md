# FastAPI와 Webhook

## Webhook이란?

Webhook은 **이벤트 기반 푸시 알림 시스템**입니다.

### Polling vs Webhook

```
Polling 방식 (풀링):
┌─────────┐     "새 데이터 있어?"     ┌─────────┐
│ 클라이언트 │ ─────────────────────→ │  서버   │
│         │ ←───────────────────── │         │
│         │     "없어" / "있어"      │         │
└─────────┘                         └─────────┘
  ↓ 1초 후 다시 질문... (리소스 낭비)

Webhook 방식 (푸시):
┌─────────┐                         ┌─────────┐
│ 클라이언트 │ ←───────────────────── │  서버   │
│         │     "이벤트 발생했어!"    │         │
└─────────┘                         └─────────┘
  ↓ 필요할 때만 알림 (효율적)
```

### GitHub Webhook 동작 원리

```
1. 레포지토리 설정에서 Webhook URL 등록
   예: https://your-server.com/webhook/github

2. 이벤트 발생 (push, issue 생성 등)
   ↓
3. GitHub가 등록된 URL로 POST 요청
   ↓
4. 페이로드에 이벤트 상세 정보 포함
   {
     "action": "opened",
     "issue": {...},
     "sender": {...},
     "repository": {...}
   }
   ↓
5. 서버가 페이로드 처리
```

## FastAPI란?

FastAPI는 **Python 기반 현대적 웹 프레임워크**입니다.

### Flask vs FastAPI

| 특성 | Flask | FastAPI |
|-----|-------|---------|
| 비동기 지원 | 제한적 | 기본 지원 |
| 타입 힌트 | 선택 | 필수/자동 검증 |
| API 문서 | 수동 작성 | 자동 생성 |
| 성능 | 보통 | 매우 빠름 |

### 동기 vs 비동기

```python
# Flask (동기)
@app.route('/webhook')
def handle_webhook():
    data = request.json
    process_data(data)      # 블로킹! 다른 요청 대기
    save_to_db(data)        # 블로킹!
    return 'ok'

# FastAPI (비동기)
@app.post('/webhook')
async def handle_webhook(data: WebhookPayload):
    await process_data(data)  # 논블로킹! 다른 요청 처리 가능
    await save_to_db(data)    # 논블로킹!
    return {'status': 'ok'}
```

### 왜 비동기가 중요한가?

대규모 오픈소스 프로젝트에서는 **동시에 여러 Webhook**이 발생할 수 있습니다.

```
동기 처리 (1개씩 순차):
요청1 ████████░░░░░░░░░░░░ 완료
요청2 ░░░░░░░░████████░░░░ 완료
요청3 ░░░░░░░░░░░░░░░░████ 완료
→ 총 24초

비동기 처리 (동시에):
요청1 ████████ 완료
요청2 ████████ 완료
요청3 ████████ 완료
→ 총 8초
```

### FastAPI 자동 문서화

```python
@app.post('/simulation/issue')
async def create_issue(
    creator: str = Query(..., description="기여자 username"),
    title: str = Query(..., description="이슈 제목")
) -> dict:
    """
    새 이슈를 생성합니다.
    
    증분 업데이트 방식으로 T-Graph에 노드를 추가합니다.
    """
    ...
```

위 코드만으로 `/docs`에서 자동으로:
- API 스펙 문서
- 인터랙티브 테스트 UI
- 요청/응답 스키마

## 증분 업데이트와의 연결

### Webhook + FastAPI = 증분 업데이트

```
1. GitHub에서 새 커밋 푸시
   ↓
2. Webhook이 우리 서버로 POST
   ↓
3. FastAPI가 비동기로 빠르게 수신
   ↓
4. 페이로드에서 "변경분만" 추출
   ↓
5. T-Graph에 새 노드/엣지 "추가"
   ↓
6. SSE로 프론트엔드에 실시간 알림
   ↓
7. 3D 그래프에 새 노드 등장
```

### 전체 재구성이 필요 없는 이유

```python
# 기존 방식 (비효율)
async def on_webhook(event):
    all_data = await github.fetch_all_issues()
    all_data += await github.fetch_all_prs()
    all_data += await github.fetch_all_commits()
    graph.rebuild(all_data)  # 전체 재구성

# 증분 방식 (효율)
async def on_webhook(event):
    new_node = parse_event(event)
    await graph.add_node(new_node)  # 추가만
```

## 실습: Webhook 시뮬레이션

본 프로젝트에서는 실제 GitHub 대신 시뮬레이션을 사용합니다.

```bash
# 1. 새 이슈 생성 (Webhook 시뮬레이션)
curl -X POST http://localhost:8000/webhook/github \
  -H "Content-Type: application/json" \
  -H "X-GitHub-Event: issues" \
  -d '{
    "action": "opened",
    "event_type": "issues",
    "sender": {"login": "cheolsu"},
    "repository": {"name": "test-repo"},
    "payload": {
      "issue": {
        "number": 999,
        "title": "테스트 이슈"
      }
    }
  }'
```

## 핵심 요약

| 개념 | 역할 |
|-----|-----|
| **Webhook** | 변경 감지 (푸시 방식) |
| **FastAPI** | 동시 처리 (비동기) |
| **증분 업데이트** | 추가만 (효율적) |
| **SSE** | 실시간 전달 (프론트엔드) |
