"""
GitHub T-Graph Analyzer - FastAPI Backend
==========================================
GitHub 협업 데이터를 T-Graph로 시각화하는 백엔드 서버

주요 기능:
1. 더미 데이터 제공 (소규모/중규모)
2. Webhook 시뮬레이션 (실시간 업데이트)
3. T-Graph 데이터 구조 관리
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.routers import graph, webhook, simulation
from app.routers import parquet_loader
from app.services.graph_service import GraphService

# 전역 그래프 서비스 인스턴스
graph_service = GraphService()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """앱 시작/종료 시 실행되는 생명주기 관리"""
    # 시작 시: 초기 더미 데이터 로드
    graph_service.load_initial_data()
    print("✅ T-Graph 초기 데이터 로드 완료")
    yield
    # 종료 시: 정리 작업
    print("👋 서버 종료")


app = FastAPI(
    title="GitHub T-Graph Analyzer",
    description="""
    ## 🎯 목적
    GitHub의 파편화된 협업 데이터(이슈, PR, 커밋)를 
    시간 기반 그래프(T-Graph)로 시각화하여 의사결정 맥락을 파악
    
    ## 📊 T-Graph 구조
    - **수평축 (X, Y)**: 엔티티 간 관계 (기여자 ↔ 이슈 ↔ PR ↔ 파일)
    - **수직축 (Z)**: 시간 흐름 (이벤트 발생 순서)
    
    ## 🔧 주요 API
    - `/graph`: T-Graph 데이터 조회
    - `/webhook`: GitHub Webhook 시뮬레이션
    - `/simulation`: 데이터 확장/이벤트 생성
    """,
    version="0.1.0",
    lifespan=lifespan
)

# CORS 설정 (React 개발 서버 허용)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 라우터 등록
app.include_router(graph.router, prefix="/graph", tags=["Graph"])
app.include_router(webhook.router, prefix="/webhook", tags=["Webhook"])
app.include_router(simulation.router, prefix="/simulation", tags=["Simulation"])
app.include_router(parquet_loader.router, prefix="/parquet", tags=["Parquet"])

@app.get("/", tags=["Health"])
async def root():
    """서버 상태 확인"""
    return {
        "status": "running",
        "message": "GitHub T-Graph Analyzer API",
        "docs": "/docs"
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """헬스 체크 엔드포인트"""
    stats = graph_service.get_stats()
    return {
        "status": "healthy",
        "graph_stats": stats
    }
