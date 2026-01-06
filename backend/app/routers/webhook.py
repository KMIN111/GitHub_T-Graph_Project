"""
Webhook API 라우터
==================

GitHub Webhook 시뮬레이션

실제 GitHub Webhook 구조:
1. GitHub에서 이벤트 발생 (push, issue, PR 등)
2. GitHub가 설정된 URL로 POST 요청 (페이로드 포함)
3. 서버가 페이로드 파싱 후 처리
4. 실시간으로 클라이언트에 업데이트 전송

증분 업데이트가 가능한 이유:
- Webhook은 "변경된 것만" 알려줌
- 전체 데이터를 다시 가져올 필요 없음
- 새 노드/엣지만 추가하면 됨
"""

from fastapi import APIRouter, Depends, HTTPException, Header
from datetime import datetime
from typing import Optional
import hmac
import hashlib

from app.models.graph_models import WebhookPayload, Node, Edge, Event, NodeType, EdgeType, NODE_VISUAL_CONFIG
from app.services.graph_service import GraphService, get_graph_service

router = APIRouter()

# 실제 환경에서는 환경변수로 관리
WEBHOOK_SECRET = "test_secret_for_demo"


def verify_signature(payload: str, signature: str) -> bool:
    """
    GitHub Webhook 서명 검증 (시뮬레이션)
    
    실제로는 X-Hub-Signature-256 헤더를 검증
    """
    expected = hmac.new(
        WEBHOOK_SECRET.encode(),
        payload.encode(),
        hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(f"sha256={expected}", signature)


@router.post("/github")
async def handle_github_webhook(
    payload: WebhookPayload,
    x_github_event: Optional[str] = Header(None, alias="X-GitHub-Event"),
    service: GraphService = Depends(get_graph_service)
):
    """
    GitHub Webhook 수신 엔드포인트 (시뮬레이션)
    
    지원 이벤트:
    - issues: 이슈 생성/수정/닫기
    - pull_request: PR 생성/머지/닫기
    - push: 커밋 푸시
    - issue_comment: 이슈 코멘트
    - pull_request_review: PR 리뷰
    
    실제 GitHub Webhook 헤더:
    - X-GitHub-Event: 이벤트 타입
    - X-Hub-Signature-256: 페이로드 서명
    - X-GitHub-Delivery: 배달 ID
    """
    
    event_type = x_github_event or payload.event_type
    now = datetime.now()
    
    results = []
    
    if event_type == "issues":
        # 이슈 이벤트 처리
        result = await _handle_issue_event(payload, now, service)
        results.append(result)
    
    elif event_type == "pull_request":
        # PR 이벤트 처리
        result = await _handle_pr_event(payload, now, service)
        results.append(result)
    
    elif event_type == "push":
        # 푸시 이벤트 처리
        result = await _handle_push_event(payload, now, service)
        results.append(result)
    
    elif event_type == "issue_comment":
        # 코멘트 이벤트 처리
        result = await _handle_comment_event(payload, now, service)
        results.append(result)
    
    else:
        raise HTTPException(400, f"Unsupported event type: {event_type}")
    
    return {
        "status": "processed",
        "event_type": event_type,
        "results": results
    }


async def _handle_issue_event(payload: WebhookPayload, timestamp: datetime, service: GraphService) -> dict:
    """이슈 이벤트 처리"""
    action = payload.action
    sender = payload.sender.get("login", "unknown")
    issue_data = payload.payload.get("issue", {})
    
    if action == "opened":
        # 새 이슈 생성
        issue = Node(
            id=f"issue_webhook_{issue_data.get('number', 0)}",
            type=NodeType.ISSUE,
            label=f"이슈#{issue_data.get('number')}: {issue_data.get('title', 'New Issue')[:20]}",
            created_at=timestamp,
            color=NODE_VISUAL_CONFIG[NodeType.ISSUE]["color"],
            size=NODE_VISUAL_CONFIG[NodeType.ISSUE]["size"],
            metadata={
                "number": issue_data.get("number"),
                "title": issue_data.get("title"),
                "state": "open",
                "body": issue_data.get("body", "")
            }
        )
        
        await service.add_node(issue)
        
        # 생성자 연결 (기존 기여자가 있다면)
        for node in service._nodes.values():
            if node.type == NodeType.CONTRIBUTOR and node.metadata.get("username") == sender:
                edge = Edge(
                    id=f"edge_webhook_{len(service._edges)}",
                    source=node.id,
                    target=issue.id,
                    type=EdgeType.CREATED,
                    created_at=timestamp
                )
                await service.add_edge(edge)
                break
        
        return {"action": "issue_created", "issue_id": issue.id}
    
    return {"action": action, "status": "processed"}


async def _handle_pr_event(payload: WebhookPayload, timestamp: datetime, service: GraphService) -> dict:
    """PR 이벤트 처리"""
    action = payload.action
    sender = payload.sender.get("login", "unknown")
    pr_data = payload.payload.get("pull_request", {})
    
    if action == "opened":
        pr = Node(
            id=f"pr_webhook_{pr_data.get('number', 0)}",
            type=NodeType.PULL_REQUEST,
            label=f"PR#{pr_data.get('number')}: {pr_data.get('title', 'New PR')[:20]}",
            created_at=timestamp,
            color=NODE_VISUAL_CONFIG[NodeType.PULL_REQUEST]["color"],
            size=NODE_VISUAL_CONFIG[NodeType.PULL_REQUEST]["size"],
            metadata={
                "number": pr_data.get("number"),
                "title": pr_data.get("title"),
                "state": "open"
            }
        )
        
        await service.add_node(pr)
        
        # 생성자 연결
        for node in service._nodes.values():
            if node.type == NodeType.CONTRIBUTOR and node.metadata.get("username") == sender:
                edge = Edge(
                    id=f"edge_webhook_{len(service._edges)}",
                    source=node.id,
                    target=pr.id,
                    type=EdgeType.CREATED,
                    created_at=timestamp
                )
                await service.add_edge(edge)
                break
        
        return {"action": "pr_created", "pr_id": pr.id}
    
    elif action == "closed" and pr_data.get("merged"):
        # 머지된 경우
        event = Event(
            id=f"event_webhook_{len(service._events)}",
            event_type="pr_merged",
            actor_id=sender,
            target_ids=[f"pr_webhook_{pr_data.get('number')}"],
            timestamp=timestamp,
            payload={"merged": True}
        )
        await service.add_event(event)
        
        return {"action": "pr_merged", "pr_number": pr_data.get("number")}
    
    return {"action": action, "status": "processed"}


async def _handle_push_event(payload: WebhookPayload, timestamp: datetime, service: GraphService) -> dict:
    """푸시 이벤트 처리 (커밋)"""
    sender = payload.sender.get("login", "unknown")
    commits = payload.payload.get("commits", [])
    
    created_nodes = []
    
    for commit_data in commits:
        commit = Node(
            id=f"commit_webhook_{commit_data.get('id', '')[:7]}",
            type=NodeType.COMMIT,
            label=f"커밋: {commit_data.get('message', 'commit')[:15]}",
            created_at=timestamp,
            color=NODE_VISUAL_CONFIG[NodeType.COMMIT]["color"],
            size=NODE_VISUAL_CONFIG[NodeType.COMMIT]["size"],
            metadata={
                "sha": commit_data.get("id"),
                "message": commit_data.get("message")
            }
        )
        
        await service.add_node(commit)
        created_nodes.append(commit.id)
        
        # 기여자 연결
        for node in service._nodes.values():
            if node.type == NodeType.CONTRIBUTOR and node.metadata.get("username") == sender:
                edge = Edge(
                    id=f"edge_webhook_{len(service._edges)}",
                    source=node.id,
                    target=commit.id,
                    type=EdgeType.CREATED,
                    created_at=timestamp
                )
                await service.add_edge(edge)
                break
        
        # 수정된 파일 처리
        for file_path in commit_data.get("modified", []) + commit_data.get("added", []):
            # 기존 파일 노드 찾기 또는 생성
            file_node = None
            for node in service._nodes.values():
                if node.type == NodeType.FILE and node.metadata.get("path") == file_path:
                    file_node = node
                    break
            
            if not file_node:
                file_node = Node(
                    id=f"file_webhook_{len(service._nodes)}",
                    type=NodeType.FILE,
                    label=file_path.split("/")[-1],
                    created_at=timestamp,
                    color=NODE_VISUAL_CONFIG[NodeType.FILE]["color"],
                    size=NODE_VISUAL_CONFIG[NodeType.FILE]["size"],
                    metadata={"path": file_path}
                )
                await service.add_node(file_node)
            
            # 커밋 → 파일 엣지
            edge = Edge(
                id=f"edge_webhook_{len(service._edges)}",
                source=commit.id,
                target=file_node.id,
                type=EdgeType.MODIFIES,
                created_at=timestamp
            )
            await service.add_edge(edge)
    
    return {"action": "commits_pushed", "commit_ids": created_nodes}


async def _handle_comment_event(payload: WebhookPayload, timestamp: datetime, service: GraphService) -> dict:
    """코멘트 이벤트 처리"""
    sender = payload.sender.get("login", "unknown")
    issue_data = payload.payload.get("issue", {})
    comment_data = payload.payload.get("comment", {})
    
    # 코멘트 이벤트 추가
    event = Event(
        id=f"event_webhook_{len(service._events)}",
        event_type="issue_comment",
        actor_id=sender,
        target_ids=[f"issue_{issue_data.get('number')}"],
        timestamp=timestamp,
        payload={
            "comment": comment_data.get("body", ""),
            "issue_number": issue_data.get("number")
        }
    )
    await service.add_event(event)
    
    # 기여자 → 이슈 코멘트 엣지
    for node in service._nodes.values():
        if node.type == NodeType.CONTRIBUTOR and node.metadata.get("username") == sender:
            for target in service._nodes.values():
                if target.type == NodeType.ISSUE and target.metadata.get("number") == issue_data.get("number"):
                    edge = Edge(
                        id=f"edge_webhook_{len(service._edges)}",
                        source=node.id,
                        target=target.id,
                        type=EdgeType.COMMENTED,
                        created_at=timestamp,
                        metadata={"comment": comment_data.get("body", "")[:50]}
                    )
                    await service.add_edge(edge)
                    break
            break
    
    return {"action": "comment_added", "issue_number": issue_data.get("number")}


@router.get("/info")
async def webhook_info():
    """
    Webhook 구조 설명 (교육용)
    """
    return {
        "title": "GitHub Webhook 동작 원리",
        "description": "GitHub에서 이벤트 발생 시 설정된 URL로 HTTP POST 요청을 보내는 방식",
        "flow": [
            "1. GitHub 레포지토리에서 이벤트 발생 (push, issue, PR 등)",
            "2. GitHub가 등록된 Webhook URL로 POST 요청 전송",
            "3. 페이로드에 이벤트 상세 정보 포함",
            "4. 서버가 페이로드 파싱 후 T-Graph 업데이트",
            "5. SSE/WebSocket으로 클라이언트에 실시간 전달"
        ],
        "why_incremental": {
            "reason": "Webhook은 변경분만 전달하므로 증분 업데이트 가능",
            "benefits": [
                "전체 데이터 재조회 불필요",
                "네트워크 트래픽 최소화",
                "실시간 반영 가능",
                "기존 그래프 구조 유지"
            ]
        },
        "supported_events": [
            {"event": "issues", "actions": ["opened", "closed", "edited"]},
            {"event": "pull_request", "actions": ["opened", "closed", "merged"]},
            {"event": "push", "actions": ["commits pushed"]},
            {"event": "issue_comment", "actions": ["created"]}
        ]
    }
