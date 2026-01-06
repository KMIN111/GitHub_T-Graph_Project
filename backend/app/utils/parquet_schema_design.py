"""
GitHub T-GraphRAG용 Parquet 스키마 및 샘플 데이터 생성기
==========================================================

목표: GitHub 데이터를 Parquet 파일로 저장 → T-GraphRAG 생성 → 3D 시각화
"""

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from datetime import datetime, timedelta
import random
from pathlib import Path

# ====================
# 1. Parquet 스키마 정의
# ====================

# Contributors 테이블 스키마
CONTRIBUTORS_SCHEMA = pa.schema([
    ('user_id', pa.string()),          # GitHub user ID
    ('username', pa.string()),         # GitHub username
    ('name', pa.string()),             # 실제 이름
    ('email', pa.string()),            # 이메일
    ('avatar_url', pa.string()),       # 프로필 이미지
    ('created_at', pa.timestamp('ms')) # 계정 생성일
])

# Issues 테이블 스키마
ISSUES_SCHEMA = pa.schema([
    ('issue_id', pa.string()),         # 이슈 ID
    ('number', pa.int64()),            # 이슈 번호
    ('title', pa.string()),            # 제목
    ('body', pa.string()),             # 본문
    ('state', pa.string()),            # open/closed
    ('creator_id', pa.string()),       # 생성자 user_id
    ('created_at', pa.timestamp('ms')),# 생성 시간 ⭐ Z축
    ('updated_at', pa.timestamp('ms')),# 수정 시간
    ('closed_at', pa.timestamp('ms'))  # 종료 시간
])

# Pull Requests 테이블 스키마
PULL_REQUESTS_SCHEMA = pa.schema([
    ('pr_id', pa.string()),            # PR ID
    ('number', pa.int64()),            # PR 번호
    ('title', pa.string()),            # 제목
    ('body', pa.string()),             # 본문
    ('state', pa.string()),            # open/closed/merged
    ('creator_id', pa.string()),       # 생성자
    ('created_at', pa.timestamp('ms')),# 생성 시간 ⭐ Z축
    ('updated_at', pa.timestamp('ms')),
    ('merged_at', pa.timestamp('ms')), # 머지 시간
    ('base_branch', pa.string()),      # 타겟 브랜치
    ('head_branch', pa.string())       # 소스 브랜치
])

# Commits 테이블 스키마
COMMITS_SCHEMA = pa.schema([
    ('commit_id', pa.string()),        # SHA
    ('message', pa.string()),          # 커밋 메시지
    ('author_id', pa.string()),        # 작성자
    ('committer_id', pa.string()),     # 커미터
    ('created_at', pa.timestamp('ms')),# 커밋 시간 ⭐ Z축
    ('pr_id', pa.string()),            # 연관 PR (nullable)
    ('additions', pa.int64()),         # 추가 줄 수
    ('deletions', pa.int64())          # 삭제 줄 수
])

# Files 테이블 스키마
FILES_SCHEMA = pa.schema([
    ('file_id', pa.string()),          # 파일 ID
    ('path', pa.string()),             # 파일 경로
    ('filename', pa.string()),         # 파일명
    ('extension', pa.string()),        # 확장자
    ('first_seen', pa.timestamp('ms'))# 처음 등장 시간
])

# Reviews 테이블 스키마 (PR 리뷰)
REVIEWS_SCHEMA = pa.schema([
    ('review_id', pa.string()),        # 리뷰 ID
    ('pr_id', pa.string()),            # PR ID
    ('reviewer_id', pa.string()),      # 리뷰어
    ('state', pa.string()),            # approved/changes_requested/commented
    ('body', pa.string()),             # 리뷰 내용
    ('created_at', pa.timestamp('ms')) # 리뷰 시간 ⭐ Z축
])

# Comments 테이블 스키마
COMMENTS_SCHEMA = pa.schema([
    ('comment_id', pa.string()),       # 코멘트 ID
    ('issue_id', pa.string()),         # 이슈 ID (nullable)
    ('pr_id', pa.string()),            # PR ID (nullable)
    ('author_id', pa.string()),        # 작성자
    ('body', pa.string()),             # 내용
    ('created_at', pa.timestamp('ms')) # 작성 시간 ⭐ Z축
])

# Commit-File 관계 테이블 (어떤 커밋이 어떤 파일을 수정했는지)
COMMIT_FILES_SCHEMA = pa.schema([
    ('commit_id', pa.string()),        # 커밋 ID
    ('file_id', pa.string()),          # 파일 ID
    ('status', pa.string()),           # added/modified/removed
    ('additions', pa.int64()),         # 추가
    ('deletions', pa.int64())          # 삭제
])

# PR-Issue 연결 테이블 (PR이 어떤 이슈를 해결하는지)
PR_ISSUES_SCHEMA = pa.schema([
    ('pr_id', pa.string()),            # PR ID
    ('issue_id', pa.string()),         # Issue ID
    ('relationship', pa.string())      # closes/fixes/references
])


# ====================
# 2. 샘플 데이터 생성기
# ====================

class GitHubSampleDataGenerator:
    """GitHub 스타일 샘플 데이터를 Parquet로 생성"""
    
    def __init__(self, output_dir: str = "data/parquet"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.base_time = datetime(2024, 1, 1)
        
        # 샘플 데이터
        self.contributors = [
            ("user_1", "cheolsu", "김철수", "cheolsu@example.com"),
            ("user_2", "younghee", "박영희", "younghee@example.com"),
            ("user_3", "minsu", "이민수", "minsu@example.com"),
            ("user_4", "jiyoung", "최지영", "jiyoung@example.com"),
            ("user_5", "donghyun", "정동현", "donghyun@example.com"),
        ]
        
        self.issue_titles = [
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
        
        self.file_paths = [
            "src/auth.py",
            "src/api/routes.py",
            "src/models/user.py",
            "src/utils/helpers.py",
            "tests/test_auth.py",
            "README.md",
            "config.yaml",
            "requirements.txt",
        ]
    
    def _next_time(self, hours: int = 1) -> datetime:
        """시간 증가"""
        self.base_time += timedelta(hours=hours, minutes=random.randint(0, 59))
        return self.base_time
    
    def generate_all(self) -> dict:
        """모든 테이블 생성"""
        print("🚀 GitHub 샘플 데이터 생성 시작...")
        
        # 1. Contributors
        contributors_df = self._generate_contributors()
        self._save_parquet(contributors_df, "contributors.parquet", CONTRIBUTORS_SCHEMA)
        
        # 2. Files
        files_df = self._generate_files()
        self._save_parquet(files_df, "files.parquet", FILES_SCHEMA)
        
        # 3. Issues
        issues_df = self._generate_issues()
        self._save_parquet(issues_df, "issues.parquet", ISSUES_SCHEMA)
        
        # 4. Pull Requests
        prs_df = self._generate_pull_requests()
        self._save_parquet(prs_df, "pull_requests.parquet", PULL_REQUESTS_SCHEMA)
        
        # 5. Commits
        commits_df = self._generate_commits(prs_df)
        self._save_parquet(commits_df, "commits.parquet", COMMITS_SCHEMA)
        
        # 6. Reviews
        reviews_df = self._generate_reviews(prs_df, contributors_df)
        self._save_parquet(reviews_df, "reviews.parquet", REVIEWS_SCHEMA)
        
        # 7. Comments
        comments_df = self._generate_comments(issues_df, prs_df, contributors_df)
        self._save_parquet(comments_df, "comments.parquet", COMMENTS_SCHEMA)
        
        # 8. Commit-Files 관계
        commit_files_df = self._generate_commit_files(commits_df, files_df)
        self._save_parquet(commit_files_df, "commit_files.parquet", COMMIT_FILES_SCHEMA)
        
        # 9. PR-Issues 관계
        pr_issues_df = self._generate_pr_issues(prs_df, issues_df)
        self._save_parquet(pr_issues_df, "pr_issues.parquet", PR_ISSUES_SCHEMA)
        
        print(f"✅ 모든 데이터가 {self.output_dir}에 저장되었습니다!")
        
        return {
            "contributors": len(contributors_df),
            "issues": len(issues_df),
            "pull_requests": len(prs_df),
            "commits": len(commits_df),
            "files": len(files_df),
            "reviews": len(reviews_df),
            "comments": len(comments_df),
            "commit_files": len(commit_files_df),
            "pr_issues": len(pr_issues_df)
        }
    
    def _generate_contributors(self) -> pd.DataFrame:
        """Contributors 테이블 생성"""
        data = []
        for user_id, username, name, email in self.contributors:
            data.append({
                'user_id': user_id,
                'username': username,
                'name': name,
                'email': email,
                'avatar_url': f"https://github.com/{username}.png",
                'created_at': datetime(2023, 1, 1)
            })
        return pd.DataFrame(data)
    
    def _generate_files(self) -> pd.DataFrame:
        """Files 테이블 생성"""
        data = []
        for i, path in enumerate(self.file_paths):
            filename = path.split("/")[-1]
            extension = filename.split(".")[-1] if "." in filename else ""
            data.append({
                'file_id': f"file_{i+1}",
                'path': path,
                'filename': filename,
                'extension': extension,
                'first_seen': datetime(2024, 1, 1)
            })
        return pd.DataFrame(data)
    
    def _generate_issues(self) -> pd.DataFrame:
        """Issues 테이블 생성"""
        data = []
        for i, title in enumerate(self.issue_titles):
            creator = random.choice(self.contributors)
            created = self._next_time(random.randint(4, 24))
            state = random.choice(['open', 'open', 'closed'])  # 70% open
            
            data.append({
                'issue_id': f"issue_{i+1}",
                'number': i + 1,
                'title': title,
                'body': f"상세 내용: {title}",
                'state': state,
                'creator_id': creator[0],
                'created_at': created,
                'updated_at': created + timedelta(hours=random.randint(1, 48)),
                'closed_at': created + timedelta(days=random.randint(1, 7)) if state == 'closed' else None
            })
        return pd.DataFrame(data)
    
    def _generate_pull_requests(self) -> pd.DataFrame:
        """Pull Requests 테이블 생성"""
        data = []
        for i in range(8):  # 8개 PR 생성
            creator = random.choice(self.contributors)
            created = self._next_time(random.randint(8, 48))
            state = random.choice(['open', 'merged', 'merged'])  # 70% merged
            
            data.append({
                'pr_id': f"pr_{i+1}",
                'number': i + 1,
                'title': f"Fix: {random.choice(self.issue_titles)[:30]}",
                'body': "PR 상세 설명",
                'state': state,
                'creator_id': creator[0],
                'created_at': created,
                'updated_at': created + timedelta(hours=random.randint(2, 12)),
                'merged_at': created + timedelta(hours=random.randint(12, 72)) if state == 'merged' else None,
                'base_branch': 'main',
                'head_branch': f'feature/branch-{i+1}'
            })
        return pd.DataFrame(data)
    
    def _generate_commits(self, prs_df: pd.DataFrame) -> pd.DataFrame:
        """Commits 테이블 생성"""
        data = []
        commit_id = 1
        
        for _, pr in prs_df.iterrows():
            # 각 PR당 2-4개 커밋 생성
            num_commits = random.randint(2, 4)
            for j in range(num_commits):
                author = random.choice(self.contributors)
                created = pr['created_at'] + timedelta(hours=j * 2)
                
                data.append({
                    'commit_id': f"commit_{commit_id:03d}",
                    'message': f"Fix #{pr['number']}: commit {j+1}",
                    'author_id': author[0],
                    'committer_id': author[0],
                    'created_at': created,
                    'pr_id': pr['pr_id'],
                    'additions': random.randint(10, 100),
                    'deletions': random.randint(5, 50)
                })
                commit_id += 1
        
        return pd.DataFrame(data)
    
    def _generate_reviews(self, prs_df: pd.DataFrame, contributors_df: pd.DataFrame) -> pd.DataFrame:
        """Reviews 테이블 생성"""
        data = []
        review_id = 1
        
        for _, pr in prs_df.iterrows():
            # 각 PR당 1-2개 리뷰
            num_reviews = random.randint(1, 2)
            for _ in range(num_reviews):
                reviewer = random.choice(self.contributors)
                # 자기 자신 리뷰 제외
                while reviewer[0] == pr['creator_id']:
                    reviewer = random.choice(self.contributors)
                
                created = pr['created_at'] + timedelta(hours=random.randint(4, 24))
                
                data.append({
                    'review_id': f"review_{review_id}",
                    'pr_id': pr['pr_id'],
                    'reviewer_id': reviewer[0],
                    'state': random.choice(['approved', 'changes_requested', 'commented']),
                    'body': "리뷰 코멘트 내용",
                    'created_at': created
                })
                review_id += 1
        
        return pd.DataFrame(data)
    
    def _generate_comments(self, issues_df: pd.DataFrame, prs_df: pd.DataFrame, 
                          contributors_df: pd.DataFrame) -> pd.DataFrame:
        """Comments 테이블 생성"""
        data = []
        comment_id = 1
        
        # 이슈 코멘트
        for _, issue in issues_df.iterrows():
            num_comments = random.randint(0, 3)
            for _ in range(num_comments):
                author = random.choice(self.contributors)
                created = issue['created_at'] + timedelta(hours=random.randint(1, 48))
                
                data.append({
                    'comment_id': f"comment_{comment_id}",
                    'issue_id': issue['issue_id'],
                    'pr_id': None,
                    'author_id': author[0],
                    'body': "코멘트 내용",
                    'created_at': created
                })
                comment_id += 1
        
        # PR 코멘트
        for _, pr in prs_df.iterrows():
            num_comments = random.randint(0, 2)
            for _ in range(num_comments):
                author = random.choice(self.contributors)
                created = pr['created_at'] + timedelta(hours=random.randint(2, 24))
                
                data.append({
                    'comment_id': f"comment_{comment_id}",
                    'issue_id': None,
                    'pr_id': pr['pr_id'],
                    'author_id': author[0],
                    'body': "PR 코멘트",
                    'created_at': created
                })
                comment_id += 1
        
        return pd.DataFrame(data)
    
    def _generate_commit_files(self, commits_df: pd.DataFrame, files_df: pd.DataFrame) -> pd.DataFrame:
        """Commit-Files 관계 테이블 생성"""
        data = []
        
        for _, commit in commits_df.iterrows():
            # 각 커밋당 1-3개 파일 수정
            num_files = random.randint(1, 3)
            modified_files = random.sample(list(files_df['file_id']), min(num_files, len(files_df)))
            
            for file_id in modified_files:
                data.append({
                    'commit_id': commit['commit_id'],
                    'file_id': file_id,
                    'status': random.choice(['modified', 'added', 'modified']),
                    'additions': random.randint(5, 50),
                    'deletions': random.randint(0, 20)
                })
        
        return pd.DataFrame(data)
    
    def _generate_pr_issues(self, prs_df: pd.DataFrame, issues_df: pd.DataFrame) -> pd.DataFrame:
        """PR-Issues 관계 테이블 생성"""
        data = []
        
        # 일부 PR만 이슈와 연결 (60%)
        for _, pr in prs_df.iterrows():
            if random.random() < 0.6:
                issue = random.choice(issues_df.to_dict('records'))
                data.append({
                    'pr_id': pr['pr_id'],
                    'issue_id': issue['issue_id'],
                    'relationship': random.choice(['closes', 'fixes', 'references'])
                })
        
        return pd.DataFrame(data)
    
    def _save_parquet(self, df: pd.DataFrame, filename: str, schema: pa.Schema):
        """Parquet 파일 저장"""
        filepath = self.output_dir / filename
        
        # PyArrow Table로 변환 (스키마 적용)
        table = pa.Table.from_pandas(df, schema=schema)
        
        # Parquet로 저장
        pq.write_table(table, filepath, compression='snappy')
        print(f"  ✓ {filename}: {len(df)} rows")


# ====================
# 3. 실행
# ====================

if __name__ == "__main__":
    generator = GitHubSampleDataGenerator()
    stats = generator.generate_all()
    
    print("\n📊 생성된 데이터 요약:")
    for table, count in stats.items():
        print(f"  - {table}: {count} rows")
