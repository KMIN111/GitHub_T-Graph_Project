"""
백엔드 통합: Parquet 기반 T-GraphRAG 라우터
============================================

기존 프로젝트에 Parquet 데이터 로딩 기능 추가
"""

# ====================
# 파일 위치: backend/app/routers/parquet_loader.py
# ====================

from fastapi import APIRouter, HTTPException, UploadFile, File
from fastapi.responses import JSONResponse
from typing import Optional
import json
from pathlib import Path

# 위에서 만든 변환기 import (실제로는 backend/app/utils/ 에 위치)
# from app.utils.parquet_to_tgraph import ParquetToTGraphConverter
from app.services.graph_service import GraphService, get_graph_service
from app.models.graph_models import TGraphData

router = APIRouter()


@router.post("/load-from-parquet")
async def load_graph_from_parquet(
    parquet_dir: str = "data/parquet"
):
    """
    Parquet 파일에서 T-GraphRAG 데이터 로드
    
    사용법:
        POST /parquet/load-from-parquet?parquet_dir=data/parquet
    
    응답:
        - 변환된 T-Graph 데이터 (nodes, edges, time_range)
    """
    try:
        # Parquet → T-Graph 변환
        from app.utils.parquet_to_tgraph import ParquetToTGraphConverter
        
        converter = ParquetToTGraphConverter(parquet_dir)
        tgraph = converter.load_and_convert()
        
        # dict로 변환
        tgraph_dict = converter.to_dict(tgraph)
        
        return JSONResponse(content={
            "status": "success",
            "message": f"Loaded {len(tgraph.nodes)} nodes and {len(tgraph.edges)} edges",
            "data": tgraph_dict
        })
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load parquet: {str(e)}")


@router.get("/sample-data")
async def get_sample_tgraph_data():
    """
    미리 생성된 T-GraphRAG 샘플 데이터 반환
    
    사용법:
        GET /parquet/sample-data
    
    응답:
        - data/tgraph/tgraph_data.json 파일 내용
    """
    try:
        json_path = Path("data/tgraph/tgraph_data.json")
        
        if not json_path.exists():
            raise HTTPException(
                status_code=404,
                detail="Sample data not found. Run parquet_to_tgraph.py first."
            )
        
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        return JSONResponse(content={
            "status": "success",
            "data": data
        })
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generate-sample")
async def generate_sample_parquet():
    """
    GitHub 스타일 샘플 Parquet 데이터 생성
    
    사용법:
        POST /parquet/generate-sample
    
    응답:
        - 생성된 Parquet 파일 통계
    """
    try:
        from app.utils.parquet_schema_design import GitHubSampleDataGenerator
        
        generator = GitHubSampleDataGenerator()
        stats = generator.generate_all()
        
        return JSONResponse(content={
            "status": "success",
            "message": "Sample parquet files generated",
            "stats": stats
        })
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/parquet-info")
async def get_parquet_info():
    """
    Parquet 파일 구조 및 스키마 정보 반환
    """
    return {
        "title": "GitHub T-GraphRAG Parquet 스키마",
        "description": "GitHub 데이터를 Parquet 형식으로 저장하여 T-Graph 생성",
        
        "tables": {
            "contributors": {
                "description": "GitHub 기여자 정보",
                "columns": ["user_id", "username", "name", "email", "avatar_url", "created_at"]
            },
            "issues": {
                "description": "GitHub 이슈",
                "columns": ["issue_id", "number", "title", "body", "state", "creator_id", "created_at", "updated_at", "closed_at"],
                "time_field": "created_at ⭐ (Z축으로 사용)"
            },
            "pull_requests": {
                "description": "GitHub Pull Requests",
                "columns": ["pr_id", "number", "title", "state", "creator_id", "created_at", "merged_at"],
                "time_field": "created_at ⭐ (Z축으로 사용)"
            },
            "commits": {
                "description": "Git 커밋",
                "columns": ["commit_id", "message", "author_id", "created_at", "pr_id"],
                "time_field": "created_at ⭐ (Z축으로 사용)"
            },
            "files": {
                "description": "수정된 파일",
                "columns": ["file_id", "path", "filename", "extension", "first_seen"]
            },
            "reviews": {
                "description": "PR 리뷰",
                "columns": ["review_id", "pr_id", "reviewer_id", "state", "created_at"],
                "time_field": "created_at ⭐ (Z축으로 사용)"
            },
            "comments": {
                "description": "이슈/PR 코멘트",
                "columns": ["comment_id", "issue_id", "pr_id", "author_id", "body", "created_at"],
                "time_field": "created_at ⭐ (Z축으로 사용)"
            },
            "commit_files": {
                "description": "커밋-파일 관계",
                "columns": ["commit_id", "file_id", "status", "additions", "deletions"]
            },
            "pr_issues": {
                "description": "PR-이슈 해결 관계",
                "columns": ["pr_id", "issue_id", "relationship"]
            }
        },
        
        "time_axis_mapping": {
            "description": "3D 시각화에서 Z축은 시간을 나타냄",
            "implementation": [
                "1. Parquet에서 created_at 필드 추출",
                "2. 가장 빠른 시간을 Z=0으로 설정",
                "3. 각 노드의 Z 좌표 = (created_at - min_time) * scale",
                "4. 기여자 노드는 Z=0에 고정 (시간 무관)"
            ]
        },
        
        "graph_construction": {
            "nodes": [
                "Contributors (기여자)",
                "Issues (이슈)",
                "Pull Requests (PR)",
                "Commits (커밋)",
                "Files (파일)"
            ],
            "edges": [
                "CREATED: 기여자 → 이슈/PR/커밋",
                "REFERENCES: PR → 이슈, 커밋 → PR",
                "REVIEWS: 기여자 → PR",
                "MODIFIES: 커밋 → 파일",
                "RESOLVES: PR → 이슈",
                "COMMENTED: 기여자 → 이슈/PR"
            ]
        },
        
        "usage_flow": [
            "1. POST /parquet/generate-sample → Parquet 파일 생성",
            "2. POST /parquet/load-from-parquet → T-Graph 변환",
            "3. GET /graph → 프론트엔드에서 데이터 조회",
            "4. 3D 시각화 (Z축 = 시간)"
        ]
    }


# ====================
# main.py에 라우터 추가
# ====================

"""
# backend/app/main.py에 추가:

from app.routers import graph, webhook, simulation, parquet_loader

app.include_router(parquet_loader.router, prefix="/parquet", tags=["Parquet"])
"""


# ====================
# requirements.txt에 추가
# ====================

"""
pyarrow>=14.0.0
pandas>=2.0.0
"""


# ====================
# 프론트엔드 연동
# ====================

"""
프론트엔드는 기존 코드 그대로 사용 가능!

// frontend/src/utils/api.ts에 추가:

export async function loadParquetData(): Promise<TGraphData> {
  const response = await api.get('/parquet/sample-data');
  return response.data.data;
}

export async function generateSampleParquet(): Promise<unknown> {
  const response = await api.post('/parquet/generate-sample');
  return response.data;
}


// frontend/src/App.tsx에서 사용:

import { loadParquetData } from './utils/api';

const loadData = useCallback(async () => {
  try {
    setIsLoading(true);
    
    // Parquet 기반 데이터 로드
    const data = await loadParquetData();
    
    setGraphData(data);
    setError(null);
  } catch (err) {
    console.error('Failed to load data:', err);
    setError('데이터 로드 실패');
  } finally {
    setIsLoading(false);
  }
}, []);
"""


# ====================
# 실행 가이드
# ====================

"""
# 1. 필요한 패키지 설치
pip install pyarrow pandas

# 2. Parquet 샘플 데이터 생성
python parquet_schema_design.py

# 3. T-GraphRAG 변환 및 JSON 저장
python parquet_to_tgraph.py

# 4. 백엔드 서버 실행
cd backend
uvicorn app.main:app --reload --port 8000

# 5. API 테스트
curl http://localhost:8000/parquet/sample-data

# 6. 프론트엔드 실행
cd frontend
npm run dev

# 7. 브라우저에서 확인
http://localhost:5173
"""
