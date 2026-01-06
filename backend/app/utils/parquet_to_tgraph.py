"""
Parquet → T-GraphRAG 변환기
============================

목표: Parquet 파일에서 T-Graph 구조 생성
- 노드: Contributors, Issues, PRs, Commits, Files
- 엣지: 관계 (CREATED, REFERENCES, MODIFIES 등)
- 시간축: created_at을 Z축으로 매핑
"""

import pandas as pd
import pyarrow.parquet as pq
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict
from enum import Enum


# ====================
# 1. T-Graph 데이터 모델
# ====================

class NodeType(str, Enum):
    CONTRIBUTOR = "contributor"
    ISSUE = "issue"
    PULL_REQUEST = "pull_request"
    COMMIT = "commit"
    FILE = "file"

class EdgeType(str, Enum):
    CREATED = "created"          # 기여자 → 이슈/PR/커밋
    REFERENCES = "references"    # PR → 이슈
    REVIEWS = "reviews"          # 기여자 → PR
    MODIFIES = "modifies"        # 커밋 → 파일
    RESOLVES = "resolves"        # PR → 이슈 (closes/fixes)
    COMMENTED = "commented"      # 기여자 → 이슈/PR
    MERGED = "merged"            # 기여자 → PR

@dataclass
class Node:
    id: str
    type: NodeType
    label: str
    created_at: datetime
    color: str
    size: int
    metadata: dict

@dataclass
class Edge:
    id: str
    source: str
    target: str
    type: EdgeType
    created_at: datetime
    label: str
    metadata: dict

@dataclass
class TGraphData:
    nodes: List[Node]
    edges: List[Edge]
    time_range: dict
    stats: dict


# 노드 색상 설정 (기존 프로젝트와 동일)
NODE_COLORS = {
    NodeType.CONTRIBUTOR: "#4CAF50",   # 초록
    NodeType.ISSUE: "#F44336",         # 빨강
    NodeType.PULL_REQUEST: "#2196F3",  # 파랑
    NodeType.COMMIT: "#FF9800",        # 주황
    NodeType.FILE: "#9C27B0",          # 보라
}

NODE_SIZES = {
    NodeType.CONTRIBUTOR: 12,
    NodeType.ISSUE: 10,
    NodeType.PULL_REQUEST: 10,
    NodeType.COMMIT: 6,
    NodeType.FILE: 8,
}


# ====================
# 2. Parquet → T-GraphRAG 변환기
# ====================

class ParquetToTGraphConverter:
    """Parquet 데이터를 T-Graph로 변환"""
    
    def __init__(self, parquet_dir: str = "data/parquet"):
        self.parquet_dir = Path(parquet_dir)
        self.nodes: List[Node] = []
        self.edges: List[Edge] = []
        self.edge_counter = 0
    
    def load_and_convert(self) -> TGraphData:
        """전체 변환 프로세스"""
        print("🔄 Parquet → T-GraphRAG 변환 시작...")
        
        # Parquet 파일 읽기
        contributors_df = self._read_parquet("contributors.parquet")
        issues_df = self._read_parquet("issues.parquet")
        prs_df = self._read_parquet("pull_requests.parquet")
        commits_df = self._read_parquet("commits.parquet")
        files_df = self._read_parquet("files.parquet")
        reviews_df = self._read_parquet("reviews.parquet")
        comments_df = self._read_parquet("comments.parquet")
        commit_files_df = self._read_parquet("commit_files.parquet")
        pr_issues_df = self._read_parquet("pr_issues.parquet")
        
        # 1. 노드 생성
        self._create_contributor_nodes(contributors_df)
        self._create_file_nodes(files_df)
        self._create_issue_nodes(issues_df)
        self._create_pr_nodes(prs_df)
        self._create_commit_nodes(commits_df)
        
        # 2. 엣지 생성
        self._create_issue_edges(issues_df)
        self._create_pr_edges(prs_df)
        self._create_commit_edges(commits_df)
        self._create_review_edges(reviews_df)
        self._create_comment_edges(comments_df)
        self._create_commit_file_edges(commit_files_df)
        self._create_pr_issue_edges(pr_issues_df)
        
        # 3. 시간 범위 계산
        all_times = [node.created_at for node in self.nodes]
        time_range = {
            "start": min(all_times).isoformat(),
            "end": max(all_times).isoformat()
        }
        
        # 4. 통계 계산
        stats = self._calculate_stats()
        
        print(f"✅ 변환 완료: {len(self.nodes)} nodes, {len(self.edges)} edges")
        
        return TGraphData(
            nodes=self.nodes,
            edges=self.edges,
            time_range=time_range,
            stats=stats
        )
    
    def _read_parquet(self, filename: str) -> pd.DataFrame:
        """Parquet 파일 읽기"""
        filepath = self.parquet_dir / filename
        if not filepath.exists():
            print(f"⚠️  {filename} not found, skipping...")
            return pd.DataFrame()
        
        table = pq.read_table(filepath)
        df = table.to_pandas()
        print(f"  ✓ {filename}: {len(df)} rows")
        return df
    
    # --- 노드 생성 메서드 ---
    
    def _create_contributor_nodes(self, df: pd.DataFrame):
        """기여자 노드 생성"""
        for _, row in df.iterrows():
            node = Node(
                id=row['user_id'],
                type=NodeType.CONTRIBUTOR,
                label=row['name'],
                created_at=row['created_at'],
                color=NODE_COLORS[NodeType.CONTRIBUTOR],
                size=NODE_SIZES[NodeType.CONTRIBUTOR],
                metadata={
                    "username": row['username'],
                    "email": row['email'],
                    "avatar_url": row['avatar_url']
                }
            )
            self.nodes.append(node)
    
    def _create_file_nodes(self, df: pd.DataFrame):
        """파일 노드 생성"""
        for _, row in df.iterrows():
            node = Node(
                id=row['file_id'],
                type=NodeType.FILE,
                label=row['filename'],
                created_at=row['first_seen'],
                color=NODE_COLORS[NodeType.FILE],
                size=NODE_SIZES[NodeType.FILE],
                metadata={
                    "path": row['path'],
                    "extension": row['extension']
                }
            )
            self.nodes.append(node)
    
    def _create_issue_nodes(self, df: pd.DataFrame):
        """이슈 노드 생성"""
        for _, row in df.iterrows():
            node = Node(
                id=row['issue_id'],
                type=NodeType.ISSUE,
                label=f"#{row['number']}: {row['title'][:30]}...",
                created_at=row['created_at'],  # ⭐ Z축 시간
                color=NODE_COLORS[NodeType.ISSUE],
                size=NODE_SIZES[NodeType.ISSUE],
                metadata={
                    "number": int(row['number']),
                    "title": row['title'],
                    "state": row['state'],
                    "creator_id": row['creator_id']
                }
            )
            self.nodes.append(node)
    
    def _create_pr_nodes(self, df: pd.DataFrame):
        """PR 노드 생성"""
        for _, row in df.iterrows():
            node = Node(
                id=row['pr_id'],
                type=NodeType.PULL_REQUEST,
                label=f"PR#{row['number']}: {row['title'][:30]}...",
                created_at=row['created_at'],  # ⭐ Z축 시간
                color=NODE_COLORS[NodeType.PULL_REQUEST],
                size=NODE_SIZES[NodeType.PULL_REQUEST],
                metadata={
                    "number": int(row['number']),
                    "title": row['title'],
                    "state": row['state'],
                    "creator_id": row['creator_id']
                }
            )
            self.nodes.append(node)
    
    def _create_commit_nodes(self, df: pd.DataFrame):
        """커밋 노드 생성"""
        for _, row in df.iterrows():
            node = Node(
                id=row['commit_id'],
                type=NodeType.COMMIT,
                label=f"Commit: {row['message'][:20]}...",
                created_at=row['created_at'],  # ⭐ Z축 시간
                color=NODE_COLORS[NodeType.COMMIT],
                size=NODE_SIZES[NodeType.COMMIT],
                metadata={
                    "message": row['message'],
                    "author_id": row['author_id'],
                    "pr_id": row['pr_id']
                }
            )
            self.nodes.append(node)
    
    # --- 엣지 생성 메서드 ---
    
    def _create_edge(self, source: str, target: str, edge_type: EdgeType, 
                    created_at: datetime, **metadata) -> Edge:
        """엣지 헬퍼 함수"""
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
    
    def _create_issue_edges(self, df: pd.DataFrame):
        """이슈 관련 엣지 (기여자 → 이슈)"""
        for _, row in df.iterrows():
            edge = self._create_edge(
                source=row['creator_id'],
                target=row['issue_id'],
                edge_type=EdgeType.CREATED,
                created_at=row['created_at']
            )
            self.edges.append(edge)
    
    def _create_pr_edges(self, df: pd.DataFrame):
        """PR 관련 엣지 (기여자 → PR)"""
        for _, row in df.iterrows():
            edge = self._create_edge(
                source=row['creator_id'],
                target=row['pr_id'],
                edge_type=EdgeType.CREATED,
                created_at=row['created_at']
            )
            self.edges.append(edge)
    
    def _create_commit_edges(self, df: pd.DataFrame):
        """커밋 관련 엣지 (기여자 → 커밋, 커밋 → PR)"""
        for _, row in df.iterrows():
            # 기여자 → 커밋
            edge1 = self._create_edge(
                source=row['author_id'],
                target=row['commit_id'],
                edge_type=EdgeType.CREATED,
                created_at=row['created_at']
            )
            self.edges.append(edge1)
            
            # 커밋 → PR (if exists)
            if pd.notna(row['pr_id']):
                edge2 = self._create_edge(
                    source=row['commit_id'],
                    target=row['pr_id'],
                    edge_type=EdgeType.REFERENCES,
                    created_at=row['created_at']
                )
                self.edges.append(edge2)
    
    def _create_review_edges(self, df: pd.DataFrame):
        """리뷰 엣지 (기여자 → PR)"""
        for _, row in df.iterrows():
            edge = self._create_edge(
                source=row['reviewer_id'],
                target=row['pr_id'],
                edge_type=EdgeType.REVIEWS,
                created_at=row['created_at'],
                review_state=row['state']
            )
            self.edges.append(edge)
    
    def _create_comment_edges(self, df: pd.DataFrame):
        """코멘트 엣지 (기여자 → 이슈/PR)"""
        for _, row in df.iterrows():
            target = row['issue_id'] if pd.notna(row['issue_id']) else row['pr_id']
            if pd.notna(target):
                edge = self._create_edge(
                    source=row['author_id'],
                    target=target,
                    edge_type=EdgeType.COMMENTED,
                    created_at=row['created_at']
                )
                self.edges.append(edge)
    
    def _create_commit_file_edges(self, df: pd.DataFrame):
        """커밋-파일 엣지 (커밋 → 파일)"""
        for _, row in df.iterrows():
            edge = self._create_edge(
                source=row['commit_id'],
                target=row['file_id'],
                edge_type=EdgeType.MODIFIES,
                created_at=datetime.now(),  # 커밋 시간 사용 (별도 테이블이라 현재시간)
                status=row['status'],
                additions=int(row['additions']),
                deletions=int(row['deletions'])
            )
            self.edges.append(edge)
    
    def _create_pr_issue_edges(self, df: pd.DataFrame):
        """PR-이슈 해결 엣지 (PR → 이슈)"""
        for _, row in df.iterrows():
            edge = self._create_edge(
                source=row['pr_id'],
                target=row['issue_id'],
                edge_type=EdgeType.RESOLVES,
                created_at=datetime.now(),  # PR 생성 시간 사용
                relationship=row['relationship']
            )
            self.edges.append(edge)
    
    def _calculate_stats(self) -> dict:
        """통계 계산"""
        node_types = {}
        for node in self.nodes:
            node_type = node.type.value
            node_types[node_type] = node_types.get(node_type, 0) + 1
        
        return {
            "node_count": len(self.nodes),
            "edge_count": len(self.edges),
            "node_types": node_types
        }
    
    def to_dict(self, tgraph: TGraphData) -> dict:
        """JSON 직렬화 가능한 dict로 변환"""
        return {
            "nodes": [
                {
                    **asdict(node),
                    "type": node.type.value,
                    "created_at": node.created_at.isoformat()
                }
                for node in tgraph.nodes
            ],
            "edges": [
                {
                    **asdict(edge),
                    "type": edge.type.value,
                    "created_at": edge.created_at.isoformat()
                }
                for edge in tgraph.edges
            ],
            "time_range": tgraph.time_range,
            "stats": tgraph.stats
        }


# ====================
# 3. 사용 예제
# ====================

if __name__ == "__main__":
    # 1. Parquet 데이터 생성 (이미 생성되어 있다면 스킵)
    from app.utils.parquet_schema_design import GitHubSampleDataGenerator
    
    print("=" * 60)
    print("Step 1: Parquet 샘플 데이터 생성")
    print("=" * 60)
    generator = GitHubSampleDataGenerator()
    generator.generate_all()
    
    print("\n" + "=" * 60)
    print("Step 2: Parquet → T-GraphRAG 변환")
    print("=" * 60)
    
    # 2. T-GraphRAG 변환
    converter = ParquetToTGraphConverter()
    tgraph = converter.load_and_convert()
    
    # 3. 결과 확인
    print(f"\n📊 T-GraphRAG 통계:")
    print(f"  - 전체 노드: {len(tgraph.nodes)}")
    print(f"  - 전체 엣지: {len(tgraph.edges)}")
    print(f"  - 시간 범위: {tgraph.time_range['start']} ~ {tgraph.time_range['end']}")
    print(f"  - 노드 타입별:")
    for node_type, count in tgraph.stats['node_types'].items():
        print(f"    • {node_type}: {count}")
    
    # 4. JSON으로 저장 (FastAPI에서 사용)
    import json
    from pathlib import Path
    
    output_dir = Path("data/tgraph")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    tgraph_dict = converter.to_dict(tgraph)
    
    with open(output_dir / "tgraph_data.json", "w", encoding="utf-8") as f:
        json.dump(tgraph_dict, f, ensure_ascii=False, indent=2)
    
    print(f"\n✅ T-GraphRAG 데이터가 {output_dir}/tgraph_data.json에 저장되었습니다!")
    print("\n💡 이제 이 데이터를 FastAPI 백엔드에 통합하고 3D 시각화할 수 있습니다.")
