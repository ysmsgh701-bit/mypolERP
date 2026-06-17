-- Poland ERP — SQLite 스키마 골격 (v0.1)
-- 적재 전 반드시: PRAGMA foreign_keys = ON;

-- ══════════════════════════════════════════
-- MASTERS
-- ══════════════════════════════════════════

CREATE TABLE IF NOT EXISTS entity_master (
    entity_id   TEXT PRIMARY KEY,          -- 'LVP', 'ECO', 'CONSOL'
    entity_name TEXT NOT NULL,
    currency    TEXT NOT NULL DEFAULT 'PLN',
    is_active   INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS account_master (
    account_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_id    TEXT NOT NULL REFERENCES entity_master(entity_id),
    source_code  TEXT NOT NULL,            -- Symfonia 원천 계정코드
    source_name  TEXT NOT NULL,
    kifrs_code   TEXT,                     -- K-IFRS 매핑 (NULL = 'UNMAP' 격리)
    kifrs_name   TEXT,
    is_pending   INTEGER NOT NULL DEFAULT 0,  -- 1 = 미확정, 배너 표시
    UNIQUE(entity_id, source_code)
);

CREATE TABLE IF NOT EXISTS vendor_master (
    vendor_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_id       TEXT NOT NULL REFERENCES entity_master(entity_id),
    vendor_code     TEXT,
    vendor_name_raw TEXT NOT NULL,         -- 원본 표기
    vendor_name_std TEXT NOT NULL,         -- 표준화 표기 (fuzzy+사람검수)
    vendor_type     TEXT,                  -- 'CUSTOMER' | 'SUPPLIER' | 'BOTH'
    is_active       INTEGER NOT NULL DEFAULT 1,
    UNIQUE(entity_id, vendor_name_std)
);

CREATE TABLE IF NOT EXISTS tax_rate_matrix (
    tax_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_id    TEXT NOT NULL REFERENCES entity_master(entity_id),
    tax_code     TEXT NOT NULL,            -- 예: '298', '26', 'ZAKUP'
    rate         REAL,                     -- 실효세율 (NULL = PENDING)
    is_pending   INTEGER NOT NULL DEFAULT 0,  -- 1 = 13.3% 등 미결
    note         TEXT,
    UNIQUE(entity_id, tax_code)
);

CREATE TABLE IF NOT EXISTS tax_calendar (
    cal_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_id   TEXT NOT NULL REFERENCES entity_master(entity_id),
    tax_type    TEXT NOT NULL,             -- 'VAT', 'CIT', 'ZUS', 'PIT-4R'
    due_date    TEXT NOT NULL,             -- YYYY-MM-DD
    confirmed   INTEGER NOT NULL DEFAULT 0,
    law_ref     TEXT,                      -- 법령근거
    note        TEXT
);

CREATE TABLE IF NOT EXISTS payroll_master (
    payroll_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_id     TEXT NOT NULL REFERENCES entity_master(entity_id),
    employee_code TEXT NOT NULL,
    pay_month     TEXT NOT NULL,           -- YYYY-MM (귀속월)
    base_pln      REAL,
    base_usd      REAL,                    -- USD 지급자 별도 컬럼
    usd_rate      REAL,                    -- ZUS 계산용 PLN환산율
    total_pln     REAL,
    UNIQUE(entity_id, employee_code, pay_month)
);

-- ══════════════════════════════════════════
-- TRANSACTIONS
-- ══════════════════════════════════════════

CREATE TABLE IF NOT EXISTS ar_master (
    ar_id           INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_id       TEXT NOT NULL REFERENCES entity_master(entity_id),
    invoice_no      TEXT NOT NULL,
    vendor_id       INTEGER NOT NULL REFERENCES vendor_master(vendor_id),
    issue_date      TEXT NOT NULL,         -- YYYY-MM-DD
    due_date        TEXT,
    expected_date   TEXT,
    amount_local    REAL NOT NULL,
    currency        TEXT NOT NULL,
    amount_pln      REAL NOT NULL,
    rate            REAL,
    rate_date       TEXT,
    status          TEXT NOT NULL DEFAULT 'N',   -- 'Y'=수금완료, 'N'=미수
    collected_date  TEXT,
    age_bucket      TEXT,                  -- 'PAID','current','D30','D60','D90','D90+'
    source_file     TEXT,
    loaded_at       TEXT DEFAULT (datetime('now')),
    UNIQUE(entity_id, invoice_no)
);

CREATE TABLE IF NOT EXISTS ap_master (
    ap_id           INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_id       TEXT NOT NULL REFERENCES entity_master(entity_id),
    invoice_no      TEXT NOT NULL,
    vendor_id       INTEGER NOT NULL REFERENCES vendor_master(vendor_id),
    issue_date      TEXT,
    report_month    TEXT,
    due_date        TEXT,
    expected_date   TEXT,
    amount_local    REAL NOT NULL,
    currency        TEXT NOT NULL,
    amount_pln      REAL NOT NULL,
    rate            REAL,
    rate_date       TEXT,
    status          TEXT NOT NULL DEFAULT 'N',   -- 'Y'=지급완료, 'N'=미지급
    paid_date       TEXT,
    age_bucket      TEXT,
    source_file     TEXT,
    loaded_at       TEXT DEFAULT (datetime('now')),
    UNIQUE(entity_id, invoice_no)
);

CREATE TABLE IF NOT EXISTS bank_txn (
    txn_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_id   TEXT NOT NULL REFERENCES entity_master(entity_id),
    bank_name   TEXT NOT NULL,
    account_no  TEXT,
    txn_date    TEXT NOT NULL,
    value_date  TEXT,
    amount      REAL NOT NULL,
    currency    TEXT NOT NULL DEFAULT 'PLN',
    balance_end REAL,
    txn_type    TEXT,
    description TEXT,
    counterpart TEXT,
    source_file TEXT,
    source_row  INTEGER,
    loaded_at   TEXT DEFAULT (datetime('now')),
    UNIQUE(entity_id, bank_name, source_file, source_row)
);

CREATE TABLE IF NOT EXISTS daily_cashflow (
    cf_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_id   TEXT NOT NULL REFERENCES entity_master(entity_id),
    cf_date     TEXT NOT NULL,
    bank_name   TEXT,
    amount_in   REAL NOT NULL DEFAULT 0,
    amount_out  REAL NOT NULL DEFAULT 0,
    balance_end REAL,
    currency    TEXT NOT NULL DEFAULT 'PLN',
    source      TEXT,
    loaded_at   TEXT DEFAULT (datetime('now')),
    UNIQUE(entity_id, cf_date, bank_name, currency)
);

CREATE TABLE IF NOT EXISTS transfer_log (
    transfer_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_id     TEXT NOT NULL REFERENCES entity_master(entity_id),
    transfer_date TEXT NOT NULL,
    amount_pln    REAL NOT NULL,
    currency      TEXT NOT NULL,
    from_account  TEXT,
    to_account    TEXT,
    status        TEXT NOT NULL DEFAULT 'DRAFT',  -- 'DRAFT'|'APPROVED'|'EXECUTED'
    created_by    TEXT,
    approved_by   TEXT,
    executed_at   TEXT,
    note          TEXT,
    -- 단일승인 격리: 단일이체 > 기준금액이면 approved_by 필수
    loaded_at     TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS gl_consol (
    gl_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_id    TEXT NOT NULL REFERENCES entity_master(entity_id),
    period       TEXT NOT NULL,            -- YYYY-MM
    account_id   INTEGER NOT NULL REFERENCES account_master(account_id),
    layer        TEXT NOT NULL DEFAULT 'INDIVIDUAL',  -- 'INDIVIDUAL'|'CONSOL_PRE'|'CONSOL_FINAL'
    debit        REAL NOT NULL DEFAULT 0,
    credit       REAL NOT NULL DEFAULT 0,
    amount_pln   REAL NOT NULL,
    interco_flag INTEGER NOT NULL DEFAULT 0,  -- 1 = 내부거래
    matched_flag INTEGER NOT NULL DEFAULT 0,  -- 1 = interco 매칭완료
    source_file  TEXT,
    loaded_at    TEXT DEFAULT (datetime('now')),
    UNIQUE(entity_id, period, account_id, layer)
);

-- ══════════════════════════════════════════
-- GL RAW (개별 트랜잭션 라인)
-- ══════════════════════════════════════════

CREATE TABLE IF NOT EXISTS gl_raw (
    raw_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_id       TEXT NOT NULL REFERENCES entity_master(entity_id),
    journal_no      TEXT,
    partial_no      TEXT,
    journal_type    TEXT,               -- LV only (Journal 컬럼)
    posting_date    TEXT,               -- YYYY-MM-DD
    operation_date  TEXT,               -- YYYY-MM-DD
    document        TEXT,
    account_code    TEXT NOT NULL,
    contra_account  TEXT,
    amount_wn       REAL NOT NULL DEFAULT 0,   -- 차변 PLN
    amount_ma       REAL NOT NULL DEFAULT 0,   -- 대변 PLN
    accounting_id   TEXT,
    description     TEXT,
    entity_name     TEXT,
    amount_wn_cur   REAL DEFAULT 0,    -- 차변 원화
    amount_ma_cur   REAL DEFAULT 0,    -- 대변 원화
    currency        TEXT,
    country         TEXT,              -- ECO only (kraj)
    issue_date      TEXT,              -- ECO only
    period          TEXT NOT NULL,     -- YYYY-MM
    source_file     TEXT,
    source_sheet    TEXT,
    source_row      INTEGER,            -- 시트 내 행 번호 (중복 방지 키)
    loaded_at       TEXT DEFAULT (datetime('now')),
    UNIQUE(entity_id, source_file, source_sheet, source_row)
);

CREATE INDEX IF NOT EXISTS idx_gl_raw_entity_period ON gl_raw(entity_id, period);
CREATE INDEX IF NOT EXISTS idx_gl_raw_account ON gl_raw(account_code);

-- ══════════════════════════════════════════
-- 아이템별 실적 (Item Performance)
-- ══════════════════════════════════════════

CREATE TABLE IF NOT EXISTS perf_item (
    perf_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    period          TEXT NOT NULL,              -- YYYY-MM
    entity_region   TEXT NOT NULL,              -- '폴란드' | '미국'
    item_cat        TEXT,                       -- 포장재 | 물류 | CKD | 기타 등
    mid_cat         TEXT,                       -- 중분류
    sub_cat         TEXT,                       -- 소분류 (프로젝트/업체명)
    qty             REAL,                       -- 납품량
    area_sqft       REAL,                       -- 임대면적(sqft)
    utilization     REAL,                       -- 가동률(%)
    rev_plan        REAL,                       -- 매출 계획 (현지통화)
    rev_actual      REAL,                       -- 매출 실적
    achieve_rate    REAL,                       -- 달성률
    cost_actual     REAL,                       -- 매입 실적
    profit_rate     REAL,                       -- 이익률
    note            TEXT,                       -- 비고
    source_file     TEXT,
    loaded_at       TEXT DEFAULT (datetime('now')),
    UNIQUE(period, entity_region, item_cat, mid_cat, sub_cat)
);

CREATE INDEX IF NOT EXISTS idx_perf_item_period ON perf_item(period);

-- ══════════════════════════════════════════
-- 초기 마스터 데이터
-- ══════════════════════════════════════════

INSERT OR IGNORE INTO entity_master VALUES
    ('LVP',   'AJ LogisValue Poland Sp. z o.o.', 'PLN', 1),
    ('ECO',   'AJ Eco Solutions Sp. z o.o.',      'PLN', 1),
    ('CONSOL','Consolidated (LVP+ECO)',            'PLN', 1);
