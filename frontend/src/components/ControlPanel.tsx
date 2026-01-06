/**
 * 컨트롤 패널 컴포넌트
 * 
 * 시뮬레이션 제어 및 상태 표시
 */

import { useState } from 'react';
import type { GraphStats, Contributor } from '../types/graph';
import { 
  createNewIssue, 
  createNewCommit, 
  runQuickDemo, 
  resetGraph,
  switchDataSize 
} from '../utils/api';

interface ControlPanelProps {
  stats: GraphStats | null;
  contributors: Contributor[];
  onDataChange: () => void;
  isConnected: boolean;
}

export default function ControlPanel({ 
  stats, 
  contributors, 
  onDataChange,
  isConnected 
}: ControlPanelProps) {
  const [selectedCreator, setSelectedCreator] = useState('cheolsu');
  const [issueTitle, setIssueTitle] = useState('');
  const [commitMessage, setCommitMessage] = useState('');
  const [filePath, setFilePath] = useState('src/new_feature.py');
  const [isLoading, setIsLoading] = useState(false);
  const [lastAction, setLastAction] = useState<string | null>(null);

  const handleCreateIssue = async () => {
    if (!issueTitle.trim()) return;
    setIsLoading(true);
    try {
      await createNewIssue({ creator: selectedCreator, title: issueTitle });
      setLastAction(`이슈 생성: "${issueTitle}"`);
      setIssueTitle('');
      onDataChange();
    } catch (error) {
      console.error('Failed to create issue:', error);
      setLastAction('이슈 생성 실패');
    }
    setIsLoading(false);
  };

  const handleCreateCommit = async () => {
    if (!commitMessage.trim()) return;
    setIsLoading(true);
    try {
      await createNewCommit({ 
        creator: selectedCreator, 
        message: commitMessage,
        file_path: filePath 
      });
      setLastAction(`커밋 생성: "${commitMessage}"`);
      setCommitMessage('');
      onDataChange();
    } catch (error) {
      console.error('Failed to create commit:', error);
      setLastAction('커밋 생성 실패');
    }
    setIsLoading(false);
  };

  const handleQuickDemo = async () => {
    setIsLoading(true);
    try {
      await runQuickDemo();
      setLastAction('빠른 데모 실행 완료');
      onDataChange();
    } catch (error) {
      console.error('Failed to run demo:', error);
      setLastAction('데모 실행 실패');
    }
    setIsLoading(false);
  };

  const handleReset = async (size: 'small' | 'medium') => {
    setIsLoading(true);
    try {
      await resetGraph(size);
      setLastAction(`그래프 초기화 (${size})`);
      onDataChange();
    } catch (error) {
      console.error('Failed to reset:', error);
      setLastAction('초기화 실패');
    }
    setIsLoading(false);
  };

  const handleSwitchSize = async (size: 'small' | 'medium') => {
    setIsLoading(true);
    try {
      await switchDataSize(size);
      setLastAction(`데이터 규모 전환: ${size === 'small' ? '소규모' : '중규모'}`);
      onDataChange();
    } catch (error) {
      console.error('Failed to switch size:', error);
      setLastAction('전환 실패');
    }
    setIsLoading(false);
  };

  return (
    <div className="bg-gray-900 text-white p-4 w-80 overflow-y-auto">
      {/* 연결 상태 */}
      <div className="flex items-center gap-2 mb-4">
        <div className={`w-3 h-3 rounded-full ${isConnected ? 'bg-green-500' : 'bg-red-500'}`} />
        <span className="text-sm">
          {isConnected ? '실시간 연결됨' : '연결 끊김'}
        </span>
      </div>

      {/* 통계 */}
      {stats && (
        <div className="bg-gray-800 rounded-lg p-3 mb-4">
          <h3 className="font-bold text-lg mb-2">📊 그래프 통계</h3>
          <div className="grid grid-cols-2 gap-2 text-sm">
            <div>노드: <span className="text-blue-400">{stats.node_count}</span></div>
            <div>엣지: <span className="text-blue-400">{stats.edge_count}</span></div>
            <div>이벤트: <span className="text-blue-400">{stats.event_count}</span></div>
            <div>규모: <span className="text-yellow-400">{stats.data_size === 'small' ? '소규모' : '중규모'}</span></div>
          </div>
          {stats.node_types && (
            <div className="mt-2 text-xs text-gray-400">
              {Object.entries(stats.node_types).map(([type, count]) => (
                <span key={type} className="mr-2">{type}: {count}</span>
              ))}
            </div>
          )}
        </div>
      )}

      {/* 데이터 규모 전환 */}
      <div className="bg-gray-800 rounded-lg p-3 mb-4">
        <h3 className="font-bold mb-2">📐 데이터 규모</h3>
        <div className="flex gap-2">
          <button
            onClick={() => handleSwitchSize('small')}
            disabled={isLoading || stats?.data_size === 'small'}
            className={`flex-1 py-2 px-3 rounded text-sm ${
              stats?.data_size === 'small' 
                ? 'bg-blue-600 text-white' 
                : 'bg-gray-700 hover:bg-gray-600'
            }`}
          >
            소규모
          </button>
          <button
            onClick={() => handleSwitchSize('medium')}
            disabled={isLoading || stats?.data_size === 'medium'}
            className={`flex-1 py-2 px-3 rounded text-sm ${
              stats?.data_size === 'medium' 
                ? 'bg-blue-600 text-white' 
                : 'bg-gray-700 hover:bg-gray-600'
            }`}
          >
            중규모
          </button>
        </div>
        <p className="text-xs text-gray-400 mt-2">
          소규모: 개념 설명용 / 중규모: 확장 시연용
        </p>
      </div>

      {/* 시뮬레이션 컨트롤 */}
      <div className="bg-gray-800 rounded-lg p-3 mb-4">
        <h3 className="font-bold mb-2">🎮 시뮬레이션</h3>
        
        {/* 기여자 선택 */}
        <div className="mb-3">
          <label className="block text-sm text-gray-400 mb-1">기여자</label>
          <select
            value={selectedCreator}
            onChange={(e) => setSelectedCreator(e.target.value)}
            className="w-full bg-gray-700 rounded px-3 py-2 text-sm"
          >
            {contributors.map((c) => (
              <option key={c.username} value={c.username}>
                {c.name} (@{c.username})
              </option>
            ))}
          </select>
        </div>

        {/* 이슈 생성 */}
        <div className="mb-3">
          <label className="block text-sm text-gray-400 mb-1">새 이슈</label>
          <input
            type="text"
            value={issueTitle}
            onChange={(e) => setIssueTitle(e.target.value)}
            placeholder="이슈 제목..."
            className="w-full bg-gray-700 rounded px-3 py-2 text-sm mb-2"
          />
          <button
            onClick={handleCreateIssue}
            disabled={isLoading || !issueTitle.trim()}
            className="w-full bg-red-600 hover:bg-red-500 disabled:bg-gray-600 py-2 rounded text-sm"
          >
            이슈 생성
          </button>
        </div>

        {/* 커밋 생성 */}
        <div className="mb-3">
          <label className="block text-sm text-gray-400 mb-1">새 커밋</label>
          <input
            type="text"
            value={filePath}
            onChange={(e) => setFilePath(e.target.value)}
            placeholder="파일 경로..."
            className="w-full bg-gray-700 rounded px-3 py-2 text-sm mb-2"
          />
          <input
            type="text"
            value={commitMessage}
            onChange={(e) => setCommitMessage(e.target.value)}
            placeholder="커밋 메시지..."
            className="w-full bg-gray-700 rounded px-3 py-2 text-sm mb-2"
          />
          <button
            onClick={handleCreateCommit}
            disabled={isLoading || !commitMessage.trim()}
            className="w-full bg-orange-600 hover:bg-orange-500 disabled:bg-gray-600 py-2 rounded text-sm"
          >
            커밋 생성
          </button>
        </div>
      </div>

      {/* 빠른 액션 */}
      <div className="bg-gray-800 rounded-lg p-3 mb-4">
        <h3 className="font-bold mb-2">⚡ 빠른 액션</h3>
        <div className="space-y-2">
          <button
            onClick={handleQuickDemo}
            disabled={isLoading}
            className="w-full bg-purple-600 hover:bg-purple-500 disabled:bg-gray-600 py-2 rounded text-sm"
          >
            🎬 빠른 데모 실행
          </button>
          <button
            onClick={() => handleReset('small')}
            disabled={isLoading}
            className="w-full bg-gray-600 hover:bg-gray-500 disabled:bg-gray-700 py-2 rounded text-sm"
          >
            🔄 초기화
          </button>
        </div>
      </div>

      {/* 마지막 액션 */}
      {lastAction && (
        <div className="bg-gray-800 rounded-lg p-3 text-sm">
          <span className="text-gray-400">마지막 액션:</span>
          <p className="text-green-400">{lastAction}</p>
        </div>
      )}

      {/* 설명 */}
      <div className="mt-4 text-xs text-gray-500">
        <h4 className="font-bold text-gray-400 mb-1">💡 T-Graph 설명</h4>
        <ul className="space-y-1">
          <li>• 수평축 (X,Y): 엔티티 간 관계</li>
          <li>• 수직축 (Z): 시간 흐름</li>
          <li>• 드래그: 회전 / 스크롤: 줌</li>
          <li>• 노드 클릭: 상세 정보</li>
        </ul>
      </div>
    </div>
  );
}
