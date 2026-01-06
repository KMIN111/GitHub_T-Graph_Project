/**
 * GitHub T-Graph Analyzer - 메인 App
 */

import { useState, useEffect, useCallback } from 'react';
import Graph3D from './components/Graph3D';
import ControlPanel from './components/ControlPanel';
import { 
  fetchGraphData, 
  fetchParquetGraphData,
  fetchGraphStats, 
  fetchContributors,
  connectSSE 
} from './utils/api';
import type { TGraphData, GraphStats, Contributor, TGraphNode, SSEMessage } from './types/graph';

export default function App() {
  const [graphData, setGraphData] = useState<TGraphData | null>(null);
  const [stats, setStats] = useState<GraphStats | null>(null);
  const [contributors, setContributors] = useState<Contributor[]>([]);
  const [selectedNode, setSelectedNode] = useState<TGraphNode | null>(null);
  const [isConnected, setIsConnected] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // 데이터 로드
const loadData = useCallback(async () => {
  try {
    setIsLoading(true);
    
    console.log('🔍 데이터 로딩 시작...');
    
    // Parquet 데이터 사용
    const data = await fetchParquetGraphData();
    console.log('✅ 데이터 로드 완료:', data);
    
    setGraphData(data);
    
    // stats 타입 체크
    if (data.stats) {
      setStats(data.stats as GraphStats);
    }
    
    // contributors 추출 (타입 명시)
    const contribs: Contributor[] = data.nodes
      .filter(n => n.type === 'contributor')
      .map(n => ({
        id: n.id,
        name: n.label,
        username: (n.metadata?.username as string) || ''
      }));
    
    console.log('👥 Contributors:', contribs);
    setContributors(contribs);
    
    setError(null);
  } catch (err) {
    console.error('❌ Failed to load data:', err);
    setError('데이터 로드 실패. 서버가 실행 중인지 확인하세요.');
  } finally {
    setIsLoading(false);
  }
}, []);

  // 초기 로드
  useEffect(() => {
    loadData();
  }, [loadData]);

  // SSE 연결 (실시간 업데이트)
  useEffect(() => {
    let eventSource: EventSource | null = null;

    const connect = () => {
      eventSource = connectSSE(
        (message: any) => {
          if (message.type === 'connected') {
            setIsConnected(true);
          } else if (message.type === 'heartbeat') {
            // 연결 유지
          } else if (message.type === 'node_added' && message.data) {
            // 노드 추가
            setGraphData(prev => {
              if (!prev) return prev;
              const node = message.data as TGraphNode;
              // 중복 체크
              if (prev.nodes.some(n => n.id === node.id)) return prev;
              return {
                ...prev,
                nodes: [...prev.nodes, node]
              };
            });
          } else if (message.type === 'edge_added' && message.data) {
            // 엣지 추가
            setGraphData(prev => {
              if (!prev) return prev;
              return {
                ...prev,
                edges: [...prev.edges, message.data as any]
              };
            });
          }
        },
        () => {
          setIsConnected(false);
          // 재연결 시도
          setTimeout(connect, 3000);
        }
      );
    };

    connect();

    return () => {
      eventSource?.close();
    };
  }, []);

  // 노드 클릭 핸들러
  const handleNodeClick = useCallback((node: TGraphNode) => {
    setSelectedNode(node);
  }, []);

  // 데이터 변경 핸들러 (시뮬레이션 후)
  const handleDataChange = useCallback(() => {
    // 약간의 딜레이 후 데이터 새로고침
    setTimeout(loadData, 500);
  }, [loadData]);

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-screen bg-gray-900 text-white">
        <div className="text-center">
          <div className="animate-spin w-12 h-12 border-4 border-blue-500 border-t-transparent rounded-full mx-auto mb-4"></div>
          <p>T-Graph 로딩 중...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex items-center justify-center h-screen bg-gray-900 text-white">
        <div className="text-center">
          <div className="text-red-500 text-6xl mb-4">⚠️</div>
          <p className="text-xl mb-4">{error}</p>
          <button
            onClick={loadData}
            className="bg-blue-600 hover:bg-blue-500 px-6 py-2 rounded"
          >
            다시 시도
          </button>
          <p className="text-sm text-gray-500 mt-4">
            백엔드 서버 실행: <code>uvicorn app.main:app --reload</code>
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="flex h-screen bg-gray-900">
      {/* 3D 그래프 영역 */}
      <div className="flex-1 relative">
        {graphData && (
          <Graph3D
            data={graphData}
            onNodeClick={handleNodeClick}
          />
        )}
        
        {/* 타이틀 */}
        <div className="absolute top-4 right-4 bg-black/70 px-4 py-2 rounded-lg">
          <h1 className="text-white font-bold">GitHub T-Graph Analyzer</h1>
          <p className="text-gray-400 text-sm">시간 기반 협업 그래프 시각화</p>
        </div>
        
        {/* 선택된 노드 정보 */}
        {selectedNode && (
          <div className="absolute bottom-4 right-4 bg-black/80 p-4 rounded-lg text-white max-w-sm">
            <div className="flex justify-between items-start mb-2">
              <h4 className="font-bold" style={{ color: selectedNode.color }}>
                {selectedNode.label}
              </h4>
              <button 
                onClick={() => setSelectedNode(null)}
                className="text-gray-400 hover:text-white"
              >
                ✕
              </button>
            </div>
            <div className="space-y-1 text-sm">
              <p><span className="text-gray-400">타입:</span> {selectedNode.type}</p>
              <p><span className="text-gray-400">ID:</span> {selectedNode.id}</p>
              <p>
                <span className="text-gray-400">생성:</span>{' '}
                {new Date(selectedNode.created_at).toLocaleString('ko-KR')}
              </p>
              {selectedNode.metadata && Object.keys(selectedNode.metadata).length > 0 && (
                <div className="mt-2 pt-2 border-t border-gray-700">
                  <p className="text-gray-400 text-xs mb-1">메타데이터:</p>
                  {Object.entries(selectedNode.metadata).map(([key, value]) => (
                    <p key={key} className="text-xs">
                      <span className="text-gray-500">{key}:</span> {String(value)}
                    </p>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}
      </div>
      
      {/* 컨트롤 패널 */}
      <ControlPanel
        stats={stats}
        contributors={contributors}
        onDataChange={handleDataChange}
        isConnected={isConnected}
      />
    </div>
  );
}
