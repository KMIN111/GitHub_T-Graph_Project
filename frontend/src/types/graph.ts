/**
 * T-Graph TypeScript 타입 정의
 */

// 노드 타입 열거형
export type NodeType = 
  | 'contributor' 
  | 'issue' 
  | 'pull_request' 
  | 'commit' 
  | 'file' 
  | 'concept';

// 엣지 타입 열거형
export type EdgeType = 
  | 'created' 
  | 'references' 
  | 'reviews' 
  | 'modifies' 
  | 'resolves' 
  | 'commented' 
  | 'merged';

// 노드 인터페이스
export interface TGraphNode {
  id: string;
  type: NodeType;
  label: string;
  created_at: string;  // ISO datetime
  color?: string;
  size?: number;
  metadata?: Record<string, unknown>;
  
  // 3D 좌표 (시각화용)
  x?: number;
  y?: number;
  z?: number;
  fx?: number;  // 고정 좌표
  fy?: number;
  fz?: number;
}

// 엣지 인터페이스
export interface TGraphEdge {
  id: string;
  source: string | TGraphNode;
  target: string | TGraphNode;
  type: EdgeType;
  created_at: string;
  label?: string;
  metadata?: Record<string, unknown>;
}

// 이벤트 인터페이스
export interface TGraphEvent {
  id: string;
  event_type: string;
  actor_id: string;
  target_ids: string[];
  timestamp: string;
  payload: Record<string, unknown>;
}

// 전체 그래프 데이터
export interface TGraphData {
  nodes: TGraphNode[];
  edges: TGraphEdge[];
  events: TGraphEvent[];
  time_range?: {
    start: string;
    end: string;
  };
  stats?: {
    node_count: number;
    edge_count: number;
    event_count: number;
    node_types?: Record<string, number>;
  };
}

// 그래프 통계
export interface GraphStats {
  node_count: number;
  edge_count: number;
  event_count: number;
  node_types: Record<string, number>;
  data_size: 'small' | 'medium';
}

// 시뮬레이션 요청
export interface NewIssueRequest {
  creator: string;
  title: string;
}

export interface NewCommitRequest {
  creator: string;
  file_path: string;
  message: string;
  pr_number?: number;
}

// SSE 업데이트 메시지
export interface SSEMessage {
  type: 'connected' | 'heartbeat' | 'node_added' | 'edge_added' | 'event_added';
  data?: TGraphNode | TGraphEdge | TGraphEvent;
  message?: string;
}

// 기여자 정보
export interface Contributor {
  id: string;
  name: string;
  username: string;
}

// 노드 타입별 시각화 설정
export const NODE_COLORS: Record<NodeType, string> = {
  contributor: '#4CAF50',   // 초록
  issue: '#F44336',         // 빨강
  pull_request: '#2196F3',  // 파랑
  commit: '#FF9800',        // 주황
  file: '#9C27B0',          // 보라
  concept: '#00BCD4',       // 청록
};

export const NODE_SIZES: Record<NodeType, number> = {
  contributor: 12,
  issue: 10,
  pull_request: 10,
  commit: 6,
  file: 8,
  concept: 8,
};

// 노드 타입 한글 이름
export const NODE_TYPE_LABELS: Record<NodeType, string> = {
  contributor: '기여자',
  issue: '이슈',
  pull_request: 'PR',
  commit: '커밋',
  file: '파일',
  concept: '개념',
};
