"""
T-Graph 서비스
=============

그래프 데이터 관리 및 증분 업데이트 처리

핵심 개념:
- In-Memory 그래프 저장 (NetworkX 유사 구조)
- 증분 업데이트: 전체 재구성 없이 노드/엣지 추가
- 이벤트 기반: 변경사항을 이벤트로 기록
"""

from datetime import datetime
from typing import Optional
import asyncio

from app.models.graph_models import (
    Node, Edge, Event, TGraphData,
    NodeType, EdgeType, NODE_VISUAL_CONFIG
)
from app.data.dummy_generator import get_small_data, get_medium_data


class GraphService:
    """
    T-Graph 관리 서비스
    
    증분 업데이트의 핵심:
    1. 기존 노드/엣지를 수정하지 않음
    2. 새로운 이벤트를 추가만 함
    3. 시간 순서대로 이벤트 정렬
    """
    
    def __init__(self):
        self._nodes: dict[str, Node] = {}
        self._edges: dict[str, Edge] = {}
        self._events: list[Event] = []
        self._subscribers: list[asyncio.Queue] = []
        self._data_size: str = "small"  # small or medium
    
    def load_initial_data(self, size: str = "small"):
        """초기 더미 데이터 로드"""
        self._data_size = size
        data = get_small_data() if size == "small" else get_medium_data()
        
        for node in data.nodes:
            self._nodes[node.id] = node
        for edge in data.edges:
            self._edges[edge.id] = edge
        self._events = data.events
    
    def get_graph_data(self) -> TGraphData:
        """현재 그래프 데이터 반환"""
        nodes = list(self._nodes.values())
        edges = list(self._edges.values())
        
        # 시간 범위 계산
        if nodes:
            times = [n.created_at for n in nodes]
            time_range = {
                "start": min(times).isoformat(),
                "end": max(times).isoformat()
            }
        else:
            time_range = None
        
        return TGraphData(
            nodes=nodes,
            edges=edges,
            events=sorted(self._events, key=lambda e: e.timestamp),
            time_range=time_range,
            stats=self.get_stats()
        )
    
    def get_stats(self) -> dict:
        """그래프 통계 반환"""
        type_counts = {}
        for node in self._nodes.values():
            type_counts[node.type.value] = type_counts.get(node.type.value, 0) + 1
        
        return {
            "node_count": len(self._nodes),
            "edge_count": len(self._edges),
            "event_count": len(self._events),
            "node_types": type_counts,
            "data_size": self._data_size
        }
    
    def switch_data_size(self, size: str) -> TGraphData:
        """데이터 규모 전환 (소규모 ↔ 중규모)"""
        self._nodes.clear()
        self._edges.clear()
        self._events.clear()
        self.load_initial_data(size)
        return self.get_graph_data()
    
    # ==========================================
    # 증분 업데이트 메서드 (Webhook 처리용)
    # ==========================================
    
    async def add_node(self, node: Node) -> dict:
        """
        노드 추가 (증분 업데이트)
        
        기존 그래프를 재구성하지 않고 새 노드만 추가
        """
        if node.id in self._nodes:
            return {"status": "exists", "node_id": node.id}
        
        # 시각화 설정 적용
        if not node.color:
            config = NODE_VISUAL_CONFIG.get(node.type, {})
            node.color = config.get("color", "#888888")
            node.size = config.get("size", 8)
        
        self._nodes[node.id] = node
        
        # 구독자에게 알림 (실시간 업데이트)
        await self._notify_subscribers({
            "type": "node_added",
            "data": node.model_dump()
        })
        
        return {"status": "added", "node_id": node.id}
    
    async def add_edge(self, edge: Edge) -> dict:
        """
        엣지 추가 (증분 업데이트)
        
        기존 관계를 수정하지 않고 새 관계만 추가
        """
        if edge.id in self._edges:
            return {"status": "exists", "edge_id": edge.id}
        
        # 소스/타겟 노드 존재 확인
        if edge.source not in self._nodes or edge.target not in self._nodes:
            return {"status": "error", "message": "Source or target node not found"}
        
        self._edges[edge.id] = edge
        
        await self._notify_subscribers({
            "type": "edge_added",
            "data": edge.model_dump()
        })
        
        return {"status": "added", "edge_id": edge.id}
    
    async def add_event(self, event: Event) -> dict:
        """
        이벤트 추가 (T-Graph 핵심)
        
        이벤트 노드 방식:
        - 기존 구조를 수정하지 않음
        - 새로운 이벤트만 추가
        - 시간순 정렬 유지
        """
        self._events.append(event)
        self._events.sort(key=lambda e: e.timestamp)
        
        await self._notify_subscribers({
            "type": "event_added",
            "data": event.model_dump()
        })
        
        return {"status": "added", "event_id": event.id}
    
    # ==========================================
    # 실시간 업데이트 (SSE/WebSocket용)
    # ==========================================
    
    def subscribe(self) -> asyncio.Queue:
        """실시간 업데이트 구독"""
        queue = asyncio.Queue()
        self._subscribers.append(queue)
        return queue
    
    def unsubscribe(self, queue: asyncio.Queue):
        """구독 해제"""
        if queue in self._subscribers:
            self._subscribers.remove(queue)
    
    async def _notify_subscribers(self, message: dict):
        """모든 구독자에게 알림"""
        for queue in self._subscribers:
            await queue.put(message)
    
    # ==========================================
    # 시뮬레이션 메서드
    # ==========================================
    
    async def simulate_new_issue(self, creator_username: str, title: str) -> dict:
        """새 이슈 생성 시뮬레이션"""
        # 기여자 찾기
        creator = None
        for node in self._nodes.values():
            if node.type == NodeType.CONTRIBUTOR and node.metadata.get("username") == creator_username:
                creator = node
                break
        
        if not creator:
            return {"status": "error", "message": f"Contributor {creator_username} not found"}
        
        # 새 이슈 번호 계산
        issue_count = sum(1 for n in self._nodes.values() if n.type == NodeType.ISSUE)
        new_number = issue_count + 1
        
        now = datetime.now()
        
        # 이슈 노드 생성
        issue = Node(
            id=f"issue_{len(self._nodes)}",
            type=NodeType.ISSUE,
            label=f"이슈#{new_number}: {title[:20]}",
            created_at=now,
            color=NODE_VISUAL_CONFIG[NodeType.ISSUE]["color"],
            size=NODE_VISUAL_CONFIG[NodeType.ISSUE]["size"],
            metadata={"number": new_number, "title": title, "state": "open"}
        )
        
        # 생성 관계 엣지
        edge = Edge(
            id=f"edge_{len(self._edges)}",
            source=creator.id,
            target=issue.id,
            type=EdgeType.CREATED,
            created_at=now,
            label="created"
        )
        
        # 이벤트 기록
        event = Event(
            id=f"event_{len(self._events)}",
            event_type="issue_opened",
            actor_id=creator.id,
            target_ids=[issue.id],
            timestamp=now,
            payload={"title": title, "number": new_number}
        )
        
        # 증분 업데이트 적용
        await self.add_node(issue)
        await self.add_edge(edge)
        await self.add_event(event)
        
        return {
            "status": "created",
            "issue": issue.model_dump(),
            "edge": edge.model_dump(),
            "event": event.model_dump()
        }
    
    async def simulate_new_commit(self, creator_username: str, file_path: str, message: str, pr_number: Optional[int] = None) -> dict:
        """새 커밋 시뮬레이션"""
        # 기여자 찾기
        creator = None
        for node in self._nodes.values():
            if node.type == NodeType.CONTRIBUTOR and node.metadata.get("username") == creator_username:
                creator = node
                break
        
        if not creator:
            return {"status": "error", "message": f"Contributor {creator_username} not found"}
        
        now = datetime.now()
        results = []
        
        # 파일 노드 찾거나 생성
        file_node = None
        for node in self._nodes.values():
            if node.type == NodeType.FILE and node.metadata.get("path") == file_path:
                file_node = node
                break
        
        if not file_node:
            file_node = Node(
                id=f"file_{len(self._nodes)}",
                type=NodeType.FILE,
                label=file_path.split("/")[-1],
                created_at=now,
                color=NODE_VISUAL_CONFIG[NodeType.FILE]["color"],
                size=NODE_VISUAL_CONFIG[NodeType.FILE]["size"],
                metadata={"path": file_path}
            )
            await self.add_node(file_node)
            results.append({"type": "file", "data": file_node.model_dump()})
        
        # 커밋 노드 생성
        import random
        sha = f"{random.randint(1000000, 9999999):x}"
        commit = Node(
            id=f"commit_{len(self._nodes)}",
            type=NodeType.COMMIT,
            label=f"커밋: {message[:15]}",
            created_at=now,
            color=NODE_VISUAL_CONFIG[NodeType.COMMIT]["color"],
            size=NODE_VISUAL_CONFIG[NodeType.COMMIT]["size"],
            metadata={"sha": sha, "message": message}
        )
        await self.add_node(commit)
        results.append({"type": "commit", "data": commit.model_dump()})
        
        # 엣지 생성: 기여자 → 커밋
        edge1 = Edge(
            id=f"edge_{len(self._edges)}",
            source=creator.id,
            target=commit.id,
            type=EdgeType.CREATED,
            created_at=now,
            label="created"
        )
        await self.add_edge(edge1)
        
        # 엣지 생성: 커밋 → 파일
        edge2 = Edge(
            id=f"edge_{len(self._edges)}",
            source=commit.id,
            target=file_node.id,
            type=EdgeType.MODIFIES,
            created_at=now,
            label="modifies"
        )
        await self.add_edge(edge2)
        
        # PR 연결 (있는 경우)
        if pr_number:
            for node in self._nodes.values():
                if node.type == NodeType.PULL_REQUEST and node.metadata.get("number") == pr_number:
                    edge3 = Edge(
                        id=f"edge_{len(self._edges)}",
                        source=commit.id,
                        target=node.id,
                        type=EdgeType.REFERENCES,
                        created_at=now,
                        label="references"
                    )
                    await self.add_edge(edge3)
                    break
        
        return {
            "status": "created",
            "results": results
        }


# 전역 서비스 인스턴스 (의존성 주입용)
_graph_service: Optional[GraphService] = None

def get_graph_service() -> GraphService:
    """그래프 서비스 싱글톤 반환"""
    global _graph_service
    if _graph_service is None:
        _graph_service = GraphService()
    return _graph_service
