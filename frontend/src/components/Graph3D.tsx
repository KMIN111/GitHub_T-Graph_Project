/**
 * T-Graph 3D 시각화 컴포넌트
 * 
 * 3d-force-graph 라이브러리를 사용하여 T-Graph를 3D로 렌더링
 * - X, Y축: 엔티티 간 관계
 * - Z축: 시간 (위로 갈수록 최근)
 */

import { useEffect, useRef, useCallback, useState } from 'react';
import ForceGraph3D from '3d-force-graph';
import * as THREE from 'three';
import type { TGraphData, TGraphNode, TGraphEdge, NodeType, NODE_COLORS } from '../types/graph';

interface Graph3DProps {
  data: TGraphData;
  onNodeClick?: (node: TGraphNode) => void;
  highlightedNodes?: Set<string>;
}

// Z축 스케일 팩터 (시간을 공간으로 변환)
const TIME_SCALE = 0.001;

/**
 * 시간을 Z 좌표로 변환
 */
function timeToZ(isoTime: string, baseTime: string): number {
  const time = new Date(isoTime).getTime();
  const base = new Date(baseTime).getTime();
  return (time - base) * TIME_SCALE;
}

/**
 * 노드 색상 가져오기
 */
function getNodeColor(type: NodeType): string {
  const colors: Record<NodeType, string> = {
    contributor: '#4CAF50',
    issue: '#F44336',
    pull_request: '#2196F3',
    commit: '#FF9800',
    file: '#9C27B0',
    concept: '#00BCD4',
  };
  return colors[type] || '#888888';
}

export default function Graph3D({ data, onNodeClick, highlightedNodes }: Graph3DProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const graphRef = useRef<ReturnType<typeof ForceGraph3D> | null>(null);
  const [hoveredNode, setHoveredNode] = useState<TGraphNode | null>(null);

// 그래프 데이터 변환
const prepareGraphData = useCallback(() => {
  if (!data.nodes.length) return { nodes: [], links: [] };

  const baseTime = data.time_range?.start || data.nodes[0]?.created_at;
  const maxTime = data.time_range?.end || data.nodes[data.nodes.length - 1]?.created_at;
  
  console.log('📅 시간 범위:', baseTime, '~', maxTime);

  // Z축 정규화 함수 (시간 -> Z 좌표)
  const normalizeZ = (isoTime: string): number => {
    const time = new Date(isoTime).getTime();
    const base = new Date(baseTime).getTime();
    const max = new Date(maxTime).getTime();
    
    const range = max - base;
    if (range === 0) return 0;
    
    const position = time - base;
    
    // 0~150 범위로 정규화 (위로 갈수록 최근)
    const normalized = (position / range) * 150;
    
    console.log(`📍 ${isoTime.substring(0, 10)} -> Z: ${normalized.toFixed(1)}`);
    return normalized;
  };

  // 노드에 Z 좌표 추가 (중요: fz로 고정!)
  const nodes = data.nodes.map(node => {
    let z: number;
    
    if (node.type === 'contributor') {
      // 기여자는 Z=0 (바닥)
      z = 0;
    } else {
      // 다른 노드는 시간에 따라 배치
      z = normalizeZ(node.created_at);
    }
    
    return {
      ...node,
      z: z,
      fz: z,  // ⭐ 핵심: fz로 Z축 고정!
      color: getNodeColor(node.type as NodeType),
      size: node.size || 8,
    };
  });

  console.log('📊 노드 Z 좌표 샘플:');
  nodes.slice(0, 10).forEach(n => {
    console.log(`  ${n.label}: Z=${n.z?.toFixed(1)}`);
  });

  // 엣지를 링크로 변환
  const links = data.edges.map(edge => ({
    source: typeof edge.source === 'string' ? edge.source : edge.source.id,
    target: typeof edge.target === 'string' ? edge.target : edge.target.id,
    type: edge.type,
    color: '#666666',
  }));

  return { nodes, links };
}, [data]);

  // 그래프 초기화
  useEffect(() => {
    if (!containerRef.current) return;

    // 기존 그래프 정리
    if (graphRef.current) {
      graphRef.current._destructor?.();
    }

    const graph = ForceGraph3D()(containerRef.current)
      // 기본 설정
      .backgroundColor('#1a1a2e')
      .showNavInfo(false)
        // ⭐ 노드 드래그 비활성화
      .enableNodeDrag(false)  // 이 한 줄 추가!
      
      // 노드 설정
      .nodeLabel((node: TGraphNode) => `
        <div style="background: rgba(0,0,0,0.8); padding: 8px; border-radius: 4px; color: white;">
          <strong>${node.label}</strong><br/>
          <span style="color: ${node.color}">${node.type}</span><br/>
          <small>${new Date(node.created_at).toLocaleString('ko-KR')}</small>
        </div>
      `)
      .nodeColor((node: TGraphNode) => 
        highlightedNodes?.has(node.id) ? '#FFD700' : (node.color || '#888888')
      )
      .nodeVal((node: TGraphNode) => node.size || 8)
      .nodeOpacity(0.9)
      
      // 링크 설정
      .linkColor(() => 'rgba(255, 255, 255, 0.3)')
      .linkWidth(1)
      .linkOpacity(0.6)
      .linkDirectionalParticles(2)
      .linkDirectionalParticleWidth(2)
      .linkDirectionalParticleSpeed(0.01)
      
      // 이벤트 핸들러
      .onNodeClick((node: TGraphNode) => {
        onNodeClick?.(node);
      })
      .onNodeHover((node: TGraphNode | null) => {
        setHoveredNode(node);
        containerRef.current!.style.cursor = node ? 'pointer' : 'default';
      })
      
      // Z축 고정 (시간축)
      .d3Force('z', null)  // Z축 힘 제거
      
      // 초기 카메라 위치
      .cameraPosition({ x: 200, y: 200, z: 200 });

    graphRef.current = graph;

    // 축 가이드라인 추가
    addAxisGuides(graph);

    return () => {
      graph._destructor?.();
    };
  }, []);

  // 데이터 업데이트
  useEffect(() => {
    if (!graphRef.current) return;
    
    const graphData = prepareGraphData();
    graphRef.current.graphData(graphData);
    
    // Z 좌표 고정 적용
    setTimeout(() => {
      graphData.nodes.forEach(node => {
        if (node.fz !== undefined) {
          node.fz = node.z;
        }
      });
      graphRef.current?.graphData(graphData);
    }, 100);
  }, [data, prepareGraphData]);

  // 하이라이트 업데이트
  useEffect(() => {
    if (graphRef.current) {
      graphRef.current.nodeColor((node: TGraphNode) =>
        highlightedNodes?.has(node.id) ? '#FFD700' : (node.color || '#888888')
      );
    }
  }, [highlightedNodes]);

  return (
    <div className="relative w-full h-full">
      <div ref={containerRef} className="w-full h-full" />
      
      {/* 범례 */}
      <div className="absolute top-4 left-4 bg-black/70 p-4 rounded-lg text-white text-sm">
        <h3 className="font-bold mb-2">노드 타입</h3>
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <span className="w-3 h-3 rounded-full" style={{ backgroundColor: '#4CAF50' }}></span>
            <span>기여자</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="w-3 h-3 rounded-full" style={{ backgroundColor: '#F44336' }}></span>
            <span>이슈</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="w-3 h-3 rounded-full" style={{ backgroundColor: '#2196F3' }}></span>
            <span>PR</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="w-3 h-3 rounded-full" style={{ backgroundColor: '#FF9800' }}></span>
            <span>커밋</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="w-3 h-3 rounded-full" style={{ backgroundColor: '#9C27B0' }}></span>
            <span>파일</span>
          </div>
        </div>
        
        <h3 className="font-bold mt-4 mb-2">축 설명</h3>
        <div className="space-y-1 text-xs">
          <div>↔ X, Y: 관계 (수평)</div>
          <div>↑ Z: 시간 (수직)</div>
        </div>
      </div>
      
      {/* 호버 정보 */}
      {hoveredNode && (
        <div className="absolute bottom-4 left-4 bg-black/80 p-4 rounded-lg text-white max-w-xs">
          <h4 className="font-bold" style={{ color: hoveredNode.color }}>{hoveredNode.label}</h4>
          <p className="text-sm text-gray-300">타입: {hoveredNode.type}</p>
          <p className="text-sm text-gray-300">
            생성: {new Date(hoveredNode.created_at).toLocaleString('ko-KR')}
          </p>
          {hoveredNode.metadata && Object.keys(hoveredNode.metadata).length > 0 && (
            <div className="mt-2 text-xs text-gray-400">
              {Object.entries(hoveredNode.metadata).map(([key, value]) => (
                <div key={key}>{key}: {String(value)}</div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

/**
 * 축 가이드라인 추가
 */
function addAxisGuides(graph: ReturnType<typeof ForceGraph3D>) {
  const scene = graph.scene();
  
  // X축 (빨강)
  const xGeometry = new THREE.BufferGeometry().setFromPoints([
    new THREE.Vector3(-100, 0, 0),
    new THREE.Vector3(100, 0, 0)
  ]);
  const xMaterial = new THREE.LineBasicMaterial({ color: 0xff0000, opacity: 0.3, transparent: true });
  scene.add(new THREE.Line(xGeometry, xMaterial));
  
  // Y축 (초록)
  const yGeometry = new THREE.BufferGeometry().setFromPoints([
    new THREE.Vector3(0, -100, 0),
    new THREE.Vector3(0, 100, 0)
  ]);
  const yMaterial = new THREE.LineBasicMaterial({ color: 0x00ff00, opacity: 0.3, transparent: true });
  scene.add(new THREE.Line(yGeometry, yMaterial));
  
  // Z축 (파랑) - 시간축
  const zGeometry = new THREE.BufferGeometry().setFromPoints([
    new THREE.Vector3(0, 0, 0),
    new THREE.Vector3(0, 0, 200)
  ]);
  const zMaterial = new THREE.LineBasicMaterial({ color: 0x0088ff, opacity: 0.5, transparent: true });
  scene.add(new THREE.Line(zGeometry, zMaterial));
  
  // 바닥 그리드
  const gridHelper = new THREE.GridHelper(200, 20, 0x444444, 0x222222);
  gridHelper.rotation.x = Math.PI / 2;
  scene.add(gridHelper);
}