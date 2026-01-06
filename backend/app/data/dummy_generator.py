"""
더미 GitHub 데이터 생성기
========================

시연용 가상 GitHub 프로젝트 데이터 생성
- 소규모: 기여자 3명, 이슈 3개, PR 2개 (개념 설명용)
- 중규모: 기여자 5명, 이슈 10개, PR 8개, 커밋 20개 (확장 시연용)
"""

from datetime import datetime, timedelta
from typing import Literal
import random

from app.models.graph_models import (
    Node, Edge, Event, TGraphData,
    NodeType, EdgeType, NODE_VISUAL_CONFIG
)


class DummyDataGenerator:
    """더미 데이터 생성 클래스"""
    
    # 가상 기여자 이름
    CONTRIBUTORS = [
        ("철수", "cheolsu"),
        ("영희", "younghee"),
        ("민수", "minsu"),
        ("지영", "jiyoung"),
        ("동현", "donghyun"),
    ]
    
    # 가상 파일 목록
    FILES = [
        "src/auth.py",
        "src/api/routes.py",
        "src/models/user.py",
        "src/utils/helpers.py",
        "tests/test_auth.py",
        "README.md",
        "config.yaml",
    ]
    
    # 가상 이슈 제목
    ISSUE_TITLES = [
        "로그인 시 세션 만료 문제",
        "API 응답 속도 개선 필요",
        "비밀번호 유효성 검사 추가",
        "다크모드 지원 요청",
        "회원가입 이메일 인증 구현",
        "에러 핸들링 개선",
        "성능 모니터링 추가",
        "보안 취약점 수정",
        "코드 리팩토링",
        "문서화 개선",
    ]
    
    def __init__(self):
        self.base_time = datetime(2024, 3, 1, 9, 0, 0)
        self.node_counter = 0
        self.edge_counter = 0
        self.event_counter = 0
    
    def _next_time(self, hours: int = 1) -> datetime:
        """다음 시간 생성 (시간 간격 추가)"""
        self.base_time += timedelta(hours=hours, minutes=random.randint(0, 30))
        return self.base_time
    
    def _create_node(self, node_type: NodeType, label: str, created_at: datetime, **metadata) -> Node:
        """노드 생성 헬퍼"""
        config = NODE_VISUAL_CONFIG[node_type]
        node_id = f"{node_type.value}_{self.node_counter}"
        self.node_counter += 1
        
        return Node(
            id=node_id,
            type=node_type,
            label=label,
            created_at=created_at,
            color=config["color"],
            size=config["size"],
            metadata=metadata
        )
    
    def _create_edge(self, source: str, target: str, edge_type: EdgeType, created_at: datetime, **metadata) -> Edge:
        """엣지 생성 헬퍼"""
        edge_id = f"edge_{self.edge_counter}"
        self.edge_counter += 1
        
        return Edge(
            id=edge_id,
            source=source,
            target=target,
            type=edge_type,
            created_at=created_at,
            label=edge_type.value,
            metadata=metadata
        )
    
    def _create_event(self, event_type: str, actor_id: str, target_ids: list, timestamp: datetime, **payload) -> Event:
        """이벤트 생성 헬퍼"""
        event_id = f"event_{self.event_counter}"
        self.event_counter += 1
        
        return Event(
            id=event_id,
            event_type=event_type,
            actor_id=actor_id,
            target_ids=target_ids,
            timestamp=timestamp,
            payload=payload
        )
    
    def generate_small(self) -> TGraphData:
        """
        소규모 데이터 생성 (개념 설명용)
        
        시나리오:
        1. 철수가 이슈#1 생성 (로그인 문제)
        2. 영희가 이슈#1 해결을 위한 PR#1 생성
        3. 철수가 PR#1 코드 리뷰
        4. 영희가 PR#1 머지
        5. 민수가 새 이슈#2 생성
        """
        nodes = []
        edges = []
        events = []
        
        # === 기여자 노드 (시간과 무관하게 존재) ===
        contributors = {}
        for i, (name, username) in enumerate(self.CONTRIBUTORS[:3]):
            node = self._create_node(
                NodeType.CONTRIBUTOR, 
                name,
                datetime(2024, 1, 1),  # 기여자는 프로젝트 시작 시점
                username=username,
                avatar=f"https://github.com/{username}.png"
            )
            contributors[username] = node
            nodes.append(node)
        
        # === 타임라인 이벤트 ===
        
        # 1. 철수가 이슈#1 생성
        t1 = self._next_time(0)
        issue1 = self._create_node(
            NodeType.ISSUE,
            "이슈#1: 로그인 시 세션 만료",
            t1,
            number=1,
            state="open"
        )
        nodes.append(issue1)
        edges.append(self._create_edge(
            contributors["cheolsu"].id, issue1.id,
            EdgeType.CREATED, t1
        ))
        events.append(self._create_event(
            "issue_opened", contributors["cheolsu"].id,
            [issue1.id], t1,
            title="로그인 시 세션 만료"
        ))
        
        # 2. 영희가 PR#1 생성 (이슈#1 해결용)
        t2 = self._next_time(4)
        pr1 = self._create_node(
            NodeType.PULL_REQUEST,
            "PR#1: 세션 타임아웃 수정",
            t2,
            number=1,
            state="open"
        )
        nodes.append(pr1)
        
        # 영희 → PR 생성
        edges.append(self._create_edge(
            contributors["younghee"].id, pr1.id,
            EdgeType.CREATED, t2
        ))
        # PR → 이슈 참조
        edges.append(self._create_edge(
            pr1.id, issue1.id,
            EdgeType.REFERENCES, t2
        ))
        events.append(self._create_event(
            "pr_opened", contributors["younghee"].id,
            [pr1.id, issue1.id], t2,
            title="세션 타임아웃 수정",
            references_issue=1
        ))
        
        # 3. 파일 수정 (커밋)
        t3 = self._next_time(1)
        file1 = self._create_node(
            NodeType.FILE,
            "auth.py",
            t3,
            path="src/auth.py"
        )
        nodes.append(file1)
        
        commit1 = self._create_node(
            NodeType.COMMIT,
            "커밋: fix session",
            t3,
            sha="abc1234"
        )
        nodes.append(commit1)
        
        edges.append(self._create_edge(
            contributors["younghee"].id, commit1.id,
            EdgeType.CREATED, t3
        ))
        edges.append(self._create_edge(
            commit1.id, file1.id,
            EdgeType.MODIFIES, t3
        ))
        edges.append(self._create_edge(
            commit1.id, pr1.id,
            EdgeType.REFERENCES, t3
        ))
        
        # 4. 철수가 코드 리뷰
        t4 = self._next_time(2)
        edges.append(self._create_edge(
            contributors["cheolsu"].id, pr1.id,
            EdgeType.REVIEWS, t4,
            comment="보안 관련 확인 필요"
        ))
        events.append(self._create_event(
            "pr_review", contributors["cheolsu"].id,
            [pr1.id], t4,
            comment="보안 관련 확인 필요",
            review_state="changes_requested"
        ))
        
        # 5. 영희가 수정 후 머지
        t5 = self._next_time(3)
        edges.append(self._create_edge(
            contributors["younghee"].id, pr1.id,
            EdgeType.MERGED, t5
        ))
        edges.append(self._create_edge(
            pr1.id, issue1.id,
            EdgeType.RESOLVES, t5
        ))
        events.append(self._create_event(
            "pr_merged", contributors["younghee"].id,
            [pr1.id, issue1.id], t5,
            merged=True
        ))
        
        # 6. 민수가 새 이슈 생성
        t6 = self._next_time(24)  # 다음 날
        issue2 = self._create_node(
            NodeType.ISSUE,
            "이슈#2: API 속도 개선",
            t6,
            number=2,
            state="open"
        )
        nodes.append(issue2)
        edges.append(self._create_edge(
            contributors["minsu"].id, issue2.id,
            EdgeType.CREATED, t6
        ))
        events.append(self._create_event(
            "issue_opened", contributors["minsu"].id,
            [issue2.id], t6,
            title="API 속도 개선"
        ))
        
        return TGraphData(
            nodes=nodes,
            edges=edges,
            events=events,
            time_range={
                "start": datetime(2024, 3, 1).isoformat(),
                "end": t6.isoformat()
            },
            stats={
                "node_count": len(nodes),
                "edge_count": len(edges),
                "event_count": len(events)
            }
        )
    
    def generate_medium(self) -> TGraphData:
        """
        중규모 데이터 생성 (확장 시연용)
        
        기여자 5명, 이슈 10개, PR 8개, 커밋 20개
        """
        nodes = []
        edges = []
        events = []
        
        # 기여자 전체 추가
        contributors = {}
        for name, username in self.CONTRIBUTORS:
            node = self._create_node(
                NodeType.CONTRIBUTOR,
                name,
                datetime(2024, 1, 1),
                username=username
            )
            contributors[username] = node
            nodes.append(node)
        
        # 파일 노드 추가
        files = {}
        for filepath in self.FILES:
            filename = filepath.split("/")[-1]
            node = self._create_node(
                NodeType.FILE,
                filename,
                datetime(2024, 1, 1),
                path=filepath
            )
            files[filepath] = node
            nodes.append(node)
        
        # 이슈 생성 (10개)
        issues = []
        for i, title in enumerate(self.ISSUE_TITLES):
            t = self._next_time(random.randint(2, 8))
            creator = random.choice(list(contributors.values()))
            
            issue = self._create_node(
                NodeType.ISSUE,
                f"이슈#{i+1}: {title[:15]}...",
                t,
                number=i+1,
                title=title,
                state="open"
            )
            nodes.append(issue)
            issues.append(issue)
            
            edges.append(self._create_edge(
                creator.id, issue.id,
                EdgeType.CREATED, t
            ))
            events.append(self._create_event(
                "issue_opened", creator.id,
                [issue.id], t,
                title=title
            ))
        
        # PR 및 커밋 생성 (8개)
        prs = []
        for i in range(8):
            t = self._next_time(random.randint(4, 12))
            creator = random.choice(list(contributors.values()))
            related_issue = random.choice(issues[:min(i+3, len(issues))])
            
            pr = self._create_node(
                NodeType.PULL_REQUEST,
                f"PR#{i+1}",
                t,
                number=i+1,
                state="open" if i > 5 else "merged"
            )
            nodes.append(pr)
            prs.append(pr)
            
            edges.append(self._create_edge(
                creator.id, pr.id,
                EdgeType.CREATED, t
            ))
            edges.append(self._create_edge(
                pr.id, related_issue.id,
                EdgeType.REFERENCES, t
            ))
            
            # 각 PR에 2-3개 커밋
            for j in range(random.randint(2, 3)):
                tc = self._next_time(1)
                commit = self._create_node(
                    NodeType.COMMIT,
                    f"커밋 {i+1}-{j+1}",
                    tc,
                    sha=f"{random.randint(1000000, 9999999):x}"
                )
                nodes.append(commit)
                
                edges.append(self._create_edge(
                    creator.id, commit.id,
                    EdgeType.CREATED, tc
                ))
                edges.append(self._create_edge(
                    commit.id, pr.id,
                    EdgeType.REFERENCES, tc
                ))
                
                # 랜덤 파일 수정
                modified_file = random.choice(list(files.values()))
                edges.append(self._create_edge(
                    commit.id, modified_file.id,
                    EdgeType.MODIFIES, tc
                ))
            
            # 리뷰어 추가
            reviewer = random.choice([c for c in contributors.values() if c.id != creator.id])
            tr = self._next_time(2)
            edges.append(self._create_edge(
                reviewer.id, pr.id,
                EdgeType.REVIEWS, tr
            ))
            
            # 머지 (일부만)
            if pr.metadata.get("state") == "merged":
                tm = self._next_time(3)
                edges.append(self._create_edge(
                    creator.id, pr.id,
                    EdgeType.MERGED, tm
                ))
                edges.append(self._create_edge(
                    pr.id, related_issue.id,
                    EdgeType.RESOLVES, tm
                ))
        
        return TGraphData(
            nodes=nodes,
            edges=edges,
            events=events,
            time_range={
                "start": datetime(2024, 1, 1).isoformat(),
                "end": self.base_time.isoformat()
            },
            stats={
                "node_count": len(nodes),
                "edge_count": len(edges),
                "contributor_count": len(contributors),
                "issue_count": len(issues),
                "pr_count": len(prs)
            }
        )


# 싱글톤 인스턴스
_generator = DummyDataGenerator()

def get_small_data() -> TGraphData:
    """소규모 데이터 반환"""
    gen = DummyDataGenerator()
    return gen.generate_small()

def get_medium_data() -> TGraphData:
    """중규모 데이터 반환"""
    gen = DummyDataGenerator()
    return gen.generate_medium()
