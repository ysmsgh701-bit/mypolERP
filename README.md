# Poland ERP — 경량 엑셀 통합 대시보드

**대상:** AJ LogisValue Poland (LVP) + AJ Eco Solutions (ECO)  
**기준일(cutover):** 2026-07-01  
**SoT:** Symfonia (장부 기준, 이 시스템은 집계 레이어)

---

## 폴더 구조

```
Poland_ERP/
├── data/           ← 로컬 전용, Git 제외 (.gitignore)
│   ├── raw/        ← 소스 파일 원본 (읽기전용 보존)
│   ├── archive/    ← 해시 아카이브
│   └── db/
│       └── poland_erp.db
├── src/
│   ├── config.py   ← 전역 경로/상수
│   ├── db/
│   │   ├── schema.sql   ← SQLite DDL
│   │   └── init_db.py   ← DB 초기화
│   ├── ingest/     ← 소스별 파싱·적재 파이프 (Phase 3)
│   ├── dashboard/  ← Streamlit 4탭 대시보드 (Phase 4)
│   └── reports/    ← 주간회의 Excel 자동생성 (Phase 4)
├── scripts/
│   └── backup.py   ← 데이터 백업 루틴
└── docs/
    └── source_inventory.md
```

---

## 시작

```bash
# 1. 환경변수 설정
cp .env.example .env
# .env에서 DATA_DIR, BACKUP_DIR, DB_PATH 수정

# 2. 패키지 설치
pip install -r requirements.txt

# 3. DB 초기화 (최초 1회)
python src/db/init_db.py

# 4. 백업 테스트
python scripts/backup.py
```

---

## Phase 현황

| Phase | 내용 | 상태 |
|-------|------|------|
| 0 | 환경·백업·소스 인벤토리 | **완료** |
| 1 | 원본 진단 (GL 컬럼 매핑, 계정과목 추출) | **완료** |
| 2 | 미결 해소 (K-IFRS 매핑, VAT/CIT 확인) | 대기 |
| 3 | 스키마·적재 (GL ingest, perf_item) | **완료** |
| 4 | 대시보드 4축 | 대기 |
| 5 | 통제검증·인수인계 | 대기 |

## 적재 현황 (2026-06-17 기준)

| 테이블 | 행수 | 범위 |
|--------|------|------|
| account_master | 852 | LVP 572 / ECO 280 |
| gl_raw | 66,503 | LVP: 2022-06 ~ 2026-04 / ECO: 2023-03 ~ 2026-05 |
| gl_consol | 8,007 | 집계(entity+period+account) |
| perf_item | 214 | 2026-01 ~ 2026-05 |

---

## 규칙 (불가침)

- **데이터·.env·자격증명 → 절대 커밋 금지**
- Symfonia = SoT. 이 시스템으로 장부 수정 금지.
- 원본 파일 = 읽기전용. 해시 아카이브 보존.
- PRAGMA foreign_keys = ON 항상 활성.
