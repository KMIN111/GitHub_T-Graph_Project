"""
Simulation API 라우터
====================

시연 및 테스트를 위한 시뮬레이션 엔드포인트

사용 시나리오:
1. 버튼 클릭으로 새 이슈 생성
2. 새 커밋 발생 시뮬레이션
3. PR 생성 및 머지 과정 시뮬레이션
"""

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

from app.services.graph_service import GraphService, get_graph_service

router = APIRouter()


class NewIssueRequest(BaseModel):
    """새 이슈 생성 요청"""
    creator: str = "cheolsu"
    title: str = "새로운 이슈입니다"


class NewCommitRequest(BaseModel):
    """새 커밋 생성 요청"""
    creator: str = "younghee"
    file_path: str = "src/new_feature.py"
    message: str = "새 기능 추가"
    pr_number: Optional[int] = None


class SimulationScenario(BaseModel):
    """시뮬레이션 시나리오"""
    name: str
    steps: list[dict]


@router.post("/issue")
async def create_new_issue(
    request: NewIssueRequest,
    service: GraphService = Depends(get_graph_service)
):
    """
    새 이슈 생성 시뮬레이션
    
    T-Graph에 새 노드와 엣지가 추가되는 것을 확인
    (기존 그래프는 수정되지 않음 - 증분 업데이트)
    """
    result = await service.simulate_new_issue(request.creator, request.title)
    return result


@router.post("/commit")
async def create_new_commit(
    request: NewCommitRequest,
    service: GraphService = Depends(get_graph_service)
):
    """
    새 커밋 생성 시뮬레이션
    
    커밋 노드와 파일 연결이 추가됨
    """
    result = await service.simulate_new_commit(
        request.creator,
        request.file_path,
        request.message,
        request.pr_number
    )
    return result


@router.post("/scenario/quick-demo")
async def run_quick_demo(
    service: GraphService = Depends(get_graph_service)
):
    """
    빠른 시연 시나리오 실행
    
    1초 간격으로 여러 이벤트 발생
    - 새 이슈 생성
    - 커밋 추가
    - 코멘트 추가
    """
    import asyncio
    
    results = []
    
    # 1. 민수가 새 이슈 생성
    result1 = await service.simulate_new_issue(
        "minsu",
        "긴급: 보안 취약점 발견"
    )
    results.append({"step": 1, "action": "issue_created", "result": result1})
    
    await asyncio.sleep(0.5)
    
    # 2. 영희가 수정 커밋
    result2 = await service.simulate_new_commit(
        "younghee",
        "src/security/auth.py",
        "보안 패치 적용"
    )
    results.append({"step": 2, "action": "commit_created", "result": result2})
    
    await asyncio.sleep(0.5)
    
    # 3. 철수가 또 다른 파일 수정
    result3 = await service.simulate_new_commit(
        "cheolsu",
        "src/security/validation.py",
        "입력 검증 강화"
    )
    results.append({"step": 3, "action": "commit_created", "result": result3})
    
    return {
        "status": "completed",
        "scenario": "quick-demo",
        "steps": results,
        "message": "그래프에서 새 노드들이 추가된 것을 확인하세요!"
    }


@router.post("/reset")
async def reset_graph(
    size: str = Query("small", regex="^(small|medium)$"),
    service: GraphService = Depends(get_graph_service)
):
    """
    그래프 초기화
    
    시연 후 원래 상태로 복구
    """
    data = service.switch_data_size(size)
    return {
        "status": "reset",
        "size": size,
        "stats": data.stats
    }


@router.get("/contributors")
async def list_contributors(
    service: GraphService = Depends(get_graph_service)
):
    """
    사용 가능한 기여자 목록
    
    시뮬레이션에서 creator로 사용할 수 있는 기여자
    """
    from app.models.graph_models import NodeType
    
    contributors = []
    for node in service._nodes.values():
        if node.type == NodeType.CONTRIBUTOR:
            contributors.append({
                "id": node.id,
                "name": node.label,
                "username": node.metadata.get("username")
            })
    
    return {"contributors": contributors}


@router.get("/explain/incremental")
async def explain_incremental_update():
    """
    증분 업데이트 설명 (교육용)
    """
    return {
        "title": "증분 업데이트 (Incremental Update)",
        "definition": "전체 데이터를 다시 로드하지 않고 변경된 부분만 추가/수정하는 방식",
        
        "comparison": {
            "full_refresh": {
                "description": "전체 갱신 방식",
                "process": [
                    "1. 변경 감지",
                    "2. 전체 데이터 다시 조회",
                    "3. 기존 그래프 삭제",
                    "4. 새 그래프 전체 재구성"
                ],
                "drawbacks": [
                    "네트워크 트래픽 증가",
                    "처리 시간 증가",
                    "UI 깜빡임 발생",
                    "불필요한 리소스 사용"
                ]
            },
            "incremental": {
                "description": "증분 업데이트 방식",
                "process": [
                    "1. Webhook으로 변경분만 수신",
                    "2. 새 노드/엣지만 추가",
                    "3. 기존 구조 유지"
                ],
                "benefits": [
                    "최소한의 네트워크 사용",
                    "즉각적인 반영",
                    "부드러운 UI 전환",
                    "T-Graph 시간 연속성 유지"
                ]
            }
        },
        
        "why_tgraph_fits": {
            "reason": "T-Graph의 이벤트 노드 방식은 증분 업데이트에 최적화",
            "points": [
                "기존 노드 수정 ❌ → 새 이벤트 추가 ⭕",
                "시간은 단방향으로만 흐름",
                "과거 상태 보존 (버전 관리)",
                "변경 이력 자체가 데이터"
            ]
        },
        
        "fastapi_role": {
            "async_benefits": [
                "비동기로 여러 Webhook 동시 처리",
                "SSE로 실시간 클라이언트 알림",
                "논블로킹 I/O로 성능 최적화"
            ]
        }
    }


@router.get("/explain/tgraph")
async def explain_tgraph():
    """
    T-Graph 개념 설명 (교육용)
    """
    return {
        "title": "T-Graph (Temporal Graph)",
        "definition": "시간 개념을 포함한 그래프 구조",
        
        "axes": {
            "horizontal": {
                "name": "관계축 (X, Y)",
                "description": "엔티티 간의 관계를 나타냄",
                "examples": [
                    "기여자 → 이슈 (생성)",
                    "PR → 이슈 (참조/해결)",
                    "커밋 → 파일 (수정)"
                ]
            },
            "vertical": {
                "name": "시간축 (Z)",
                "description": "이벤트 발생 시간을 나타냄",
                "visualization": "위로 갈수록 최근, 아래로 갈수록 과거"
            }
        },
        
        "node_types": {
            "contributor": {"color": "#4CAF50", "desc": "기여자 (사람)"},
            "issue": {"color": "#F44336", "desc": "이슈"},
            "pull_request": {"color": "#2196F3", "desc": "PR"},
            "commit": {"color": "#FF9800", "desc": "커밋"},
            "file": {"color": "#9C27B0", "desc": "파일"}
        },
        
        "time_modeling_approaches": {
            "edge_property": {
                "name": "엣지 속성 방식",
                "desc": "엣지에 timestamp 속성 추가",
                "pros": "직관적, 구현 간단",
                "cons": "시간별 쿼리 어려움"
            },
            "event_node": {
                "name": "이벤트 노드 방식 ⭐",
                "desc": "PR, Commit 자체를 시간 이벤트로 취급",
                "pros": "기존 구조 수정 없이 추가만",
                "cons": "노드 수 증가"
            },
            "versioning": {
                "name": "버전 관리 방식",
                "desc": "상태 변경 시 새 버전 노드 생성",
                "pros": "이전 상태 완전 복구 가능",
                "cons": "저장 공간 증가"
            }
        },
        
        "use_cases": [
            "코드 변경 이력 추적",
            "협업 패턴 분석",
            "의사결정 맥락 파악",
            "버그 원인 추적",
            "기여자 영향력 분석"
        ]
    }
