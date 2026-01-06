/**
 * T-Graph API 클라이언트
 */

import axios from 'axios';
import type { 
  TGraphData, 
  GraphStats, 
  Contributor,
  NewIssueRequest,
  NewCommitRequest 
} from '../types/graph';

const API_BASE = 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE,
  headers: {
    'Content-Type': 'application/json',
  },
});

/**
 * 그래프 데이터 조회
 */
export async function fetchGraphData(): Promise<TGraphData> {
  const response = await api.get<TGraphData>('/graph');
  return response.data;
}

/**
 * 그래프 통계 조회
 */
export async function fetchGraphStats(): Promise<GraphStats> {
  const response = await api.get<GraphStats>('/graph/stats');
  return response.data;
}

/**
 * 데이터 규모 전환
 */
export async function switchDataSize(size: 'small' | 'medium'): Promise<{ status: string; stats: GraphStats }> {
  const response = await api.post(`/graph/switch?size=${size}`);
  return response.data;
}

/**
 * 타임라인 데이터 조회
 */
export async function fetchTimeline(): Promise<{ timeline: Array<{ timestamp: string; node_id: string; type: string; label: string }> }> {
  const response = await api.get('/graph/timeline');
  return response.data;
}

/**
 * 기여자 목록 조회
 */
export async function fetchContributors(): Promise<{ contributors: Contributor[] }> {
  const response = await api.get<{ contributors: Contributor[] }>('/simulation/contributors');
  return response.data;
}

/**
 * 새 이슈 생성 시뮬레이션
 */
export async function createNewIssue(request: NewIssueRequest): Promise<unknown> {
  const response = await api.post('/simulation/issue', request);
  return response.data;
}

/**
 * 새 커밋 생성 시뮬레이션
 */
export async function createNewCommit(request: NewCommitRequest): Promise<unknown> {
  const response = await api.post('/simulation/commit', request);
  return response.data;
}

/**
 * 빠른 데모 시나리오 실행
 */
export async function runQuickDemo(): Promise<unknown> {
  const response = await api.post('/simulation/scenario/quick-demo');
  return response.data;
}

/**
 * 그래프 초기화
 */
export async function resetGraph(size: 'small' | 'medium' = 'small'): Promise<unknown> {
  const response = await api.post(`/simulation/reset?size=${size}`);
  return response.data;
}

/**
 * SSE 연결 (실시간 업데이트)
 */
export function connectSSE(
  onMessage: (data: unknown) => void,
  onError?: (error: Event) => void
): EventSource {
  const eventSource = new EventSource(`${API_BASE}/graph/stream`);
  
  eventSource.onmessage = (event) => {
    try {
      const data = JSON.parse(event.data);
      onMessage(data);
    } catch (e) {
      console.error('SSE parse error:', e);
    }
  };
  
  eventSource.onerror = (error) => {
    console.error('SSE error:', error);
    onError?.(error);
  };
  
  return eventSource;
}

/**
 * T-Graph 설명 조회 (교육용)
 */
export async function fetchTGraphExplanation(): Promise<unknown> {
  const response = await api.get('/simulation/explain/tgraph');
  return response.data;
}

/**
 * 증분 업데이트 설명 조회 (교육용)
 */
export async function fetchIncrementalExplanation(): Promise<unknown> {
  const response = await api.get('/simulation/explain/incremental');
  return response.data;
}

/**
 * Webhook 설명 조회 (교육용)
 */
export async function fetchWebhookInfo(): Promise<unknown> {
  const response = await api.get('/webhook/info');
  return response.data;
}

/**
 * Parquet 기반 T-Graph 데이터 조회
 */
export async function fetchParquetGraphData(): Promise<TGraphData> {
  const response = await api.get('/parquet/sample-data');
  return response.data.data;  // 주의: response.data.data (중첩 구조)
}

export default api;
