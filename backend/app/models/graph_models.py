"""
T-Graph 데이터 모델
==================

노드 타입:
- Contributor: 기여자 (사람)
- Issue: 이슈
- PullRequest: PR
- Commit: 커밋
- File: 파일

엣지 타입:
- CREATED: 생성 관계
- REFERENCES: 참조 관계
- REVIEWS: 리뷰 관계
- MODIFIES: 수정 관계
- RESOLVES: 해결 관계
"""

from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import datetime
from enum import Enum


class NodeType(str, Enum):
    """노드 타입 열거형"""
    CONTRIBUTOR = "contributor"
    ISSUE = "issue"
    PULL_REQUEST = "pull_request"
    COMMIT = "commit"
    FILE = "file"
    CONCEPT = "concept"  # LLM으로 추출한 개념 (확장용)


class EdgeType(str, Enum):
    """엣지 타입 열거형"""
    CREATED = "created"           # 기여자 → 이슈/PR/커밋
    REFERENCES = "references"     # PR → 이슈
    REVIEWS = "reviews"           # 기여자 → PR (리뷰)
    MODIFIES = "modifies"         # 커밋 → 파일
    RESOLVES = "resolves"         # PR → 이슈
    COMMENTED = "commented"       # 기여자 → 이슈/PR (코멘트)
    MERGED = "merged"             # 기여자 → PR (머지)


class Node(BaseModel):
    """
    T-Graph 노드
    
    시간 속성을 포함하여 3D 그래프에서 Z축 위치 결정
    """
    id: str = Field(..., description="고유 식별자 (예: issue_123, user_alice)")
    type: NodeType = Field(..., description="노드 타입")
    label: str = Field(..., description="표시 이름")
    created_at: datetime = Field(..., description="생성 시간 (Z축 위치)")
    
    # 시각화 속성
    color: Optional[str] = Field(None, description="노드 색상")
    size: Optional[int] = Field(None, description="노드 크기")
    
    # 추가 메타데이터
    metadata: Optional[dict] = Field(default_factory=dict, description="추가 정보")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class Edge(BaseModel):
    """
    T-Graph 엣지 (관계)
    
    시간 속성을 포함하여 관계가 형성된 시점 기록
    """
    id: str = Field(..., description="엣지 고유 식별자")
    source: str = Field(..., description="출발 노드 ID")
    target: str = Field(..., description="도착 노드 ID")
    type: EdgeType = Field(..., description="관계 타입")
    created_at: datetime = Field(..., description="관계 형성 시간")
    
    # 추가 속성
    label: Optional[str] = Field(None, description="엣지 라벨")
    metadata: Optional[dict] = Field(default_factory=dict)
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class Event(BaseModel):
    """
    이벤트 노드 (T-Graph의 핵심)
    
    GitHub에서 발생하는 모든 활동을 이벤트로 기록
    기존 노드를 수정하지 않고 새 이벤트를 추가하는 방식
    """
    id: str = Field(..., description="이벤트 ID")
    event_type: str = Field(..., description="이벤트 타입 (push, issue_opened, pr_merged 등)")
    actor_id: str = Field(..., description="이벤트 발생시킨 기여자 ID")
    target_ids: list[str] = Field(default_factory=list, description="관련 노드 IDs")
    timestamp: datetime = Field(..., description="이벤트 발생 시간")
    payload: dict = Field(default_factory=dict, description="이벤트 상세 데이터")


class TGraphData(BaseModel):
    """
    T-Graph 전체 데이터 구조
    
    프론트엔드에 전달되는 그래프 데이터
    """
    nodes: list[Node] = Field(default_factory=list)
    edges: list[Edge] = Field(default_factory=list)
    events: list[Event] = Field(default_factory=list)
    
    # 메타 정보
    time_range: Optional[dict] = Field(None, description="시간 범위 {start, end}")
    stats: Optional[dict] = Field(None, description="통계 정보")


class WebhookPayload(BaseModel):
    """
    GitHub Webhook 페이로드 (시뮬레이션용)
    """
    action: str = Field(..., description="액션 타입")
    event_type: Literal["push", "issues", "pull_request", "issue_comment", "pull_request_review"]
    sender: dict = Field(..., description="이벤트 발생자")
    repository: dict = Field(..., description="레포지토리 정보")
    payload: dict = Field(default_factory=dict, description="이벤트 상세")


# 노드 타입별 시각화 설정
NODE_VISUAL_CONFIG = {
    NodeType.CONTRIBUTOR: {"color": "#4CAF50", "size": 12},  # 초록
    NodeType.ISSUE: {"color": "#F44336", "size": 10},        # 빨강
    NodeType.PULL_REQUEST: {"color": "#2196F3", "size": 10}, # 파랑
    NodeType.COMMIT: {"color": "#FF9800", "size": 6},        # 주황
    NodeType.FILE: {"color": "#9C27B0", "size": 8},          # 보라
    NodeType.CONCEPT: {"color": "#00BCD4", "size": 8},       # 청록
}
