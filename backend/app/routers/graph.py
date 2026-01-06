"""
Graph API 라우터
===============

T-Graph 데이터 조회 및 관리 API
"""

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
import asyncio
import json

from app.models.graph_models import TGraphData
from app.services.graph_service import GraphService, get_graph_service

router = APIRouter()


@router.get("", response_model=TGraphData)
async def get_graph(
    service: GraphService = Depends(get_graph_service)
):
    """
    현재 T-Graph 데이터 조회
    
    Returns:
        nodes: 모든 노드 (기여자, 이슈, PR, 커밋, 파일)
        edges: 모든 엣지 (관계)
        events: 시간순 정렬된 이벤트
        time_range: 그래프 시간 범위
        stats: 통계 정보
    """
    return service.get_graph_data()


@router.get("/stats")
async def get_stats(
    service: GraphService = Depends(get_graph_service)
):
    """그래프 통계 조회"""
    return service.get_stats()


@router.post("/switch")
async def switch_data_size(
    size: str = Query(..., regex="^(small|medium)$", description="데이터 규모: small 또는 medium"),
    service: GraphService = Depends(get_graph_service)
):
    """
    데이터 규모 전환
    
    - small: 기본 개념 설명용 (노드 ~10개)
    - medium: 확장 시연용 (노드 ~50개)
    """
    data = service.switch_data_size(size)
    return {
        "status": "switched",
        "new_size": size,
        "stats": data.stats
    }


@router.get("/stream")
async def stream_updates(
    service: GraphService = Depends(get_graph_service)
):
    """
    실시간 업데이트 스트림 (Server-Sent Events)
    
    증분 업데이트를 실시간으로 수신
    
    Example:
        const eventSource = new EventSource('/graph/stream');
        eventSource.onmessage = (e) => {
            const update = JSON.parse(e.data);
            // update.type: 'node_added', 'edge_added', 'event_added'
            // update.data: 추가된 데이터
        };
    """
    queue = service.subscribe()
    
    async def event_generator():
        try:
            # 초기 연결 메시지
            yield f"data: {json.dumps({'type': 'connected', 'message': 'SSE connected'})}\n\n"
            
            while True:
                try:
                    # 업데이트 대기 (30초 타임아웃)
                    message = await asyncio.wait_for(queue.get(), timeout=30)
                    yield f"data: {json.dumps(message, default=str)}\n\n"
                except asyncio.TimeoutError:
                    # 연결 유지용 heartbeat
                    yield f"data: {json.dumps({'type': 'heartbeat'})}\n\n"
        except asyncio.CancelledError:
            service.unsubscribe(queue)
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )


@router.get("/nodes/{node_type}")
async def get_nodes_by_type(
    node_type: str,
    service: GraphService = Depends(get_graph_service)
):
    """특정 타입의 노드만 조회"""
    data = service.get_graph_data()
    filtered = [n for n in data.nodes if n.type.value == node_type]
    return {"nodes": filtered, "count": len(filtered)}


@router.get("/timeline")
async def get_timeline(
    service: GraphService = Depends(get_graph_service)
):
    """
    시간순 이벤트 타임라인
    
    T-Graph의 Z축 (시간) 데이터 시각화용
    """
    data = service.get_graph_data()
    
    # 노드를 시간순 정렬
    sorted_nodes = sorted(data.nodes, key=lambda n: n.created_at)
    
    timeline = []
    for node in sorted_nodes:
        timeline.append({
            "timestamp": node.created_at.isoformat(),
            "node_id": node.id,
            "type": node.type.value,
            "label": node.label
        })
    
    return {
        "timeline": timeline,
        "time_range": data.time_range
    }
