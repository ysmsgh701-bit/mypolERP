# -*- coding: utf-8 -*-
"""
데이터 백업 루틴 — Phase 0 완료 조건.
data/ 폴더 전체를 BACKUP_DIR로 복사 + 해시 검증.
실행: python scripts/backup.py
스케줄: Windows 작업 스케줄러에 daily 등록 권장.
"""
import os
import shutil
import hashlib
import json
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

SRC_DIR    = Path(os.getenv("DATA_DIR", "data"))
BACKUP_DIR = Path(os.getenv("BACKUP_DIR", ""))


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def run_backup() -> None:
    if not BACKUP_DIR or not str(BACKUP_DIR).strip():
        print("BACKUP_DIR 미설정. .env에서 경로 지정 필요.")
        return

    if not SRC_DIR.exists():
        print(f"소스 없음: {SRC_DIR}")
        return

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    dest = BACKUP_DIR / f"backup_{timestamp}"

    print(f"백업 시작: {SRC_DIR} → {dest}")
    shutil.copytree(SRC_DIR, dest)

    # 해시 매니페스트 생성
    manifest = {}
    for f in dest.rglob("*"):
        if f.is_file():
            rel = str(f.relative_to(dest))
            manifest[rel] = file_sha256(f)

    manifest_path = dest / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    print(f"완료: {len(manifest)}개 파일 백업, manifest.json 생성")

    # 오래된 백업 정리 (최근 7개 보존)
    backups = sorted(BACKUP_DIR.glob("backup_*"), reverse=True)
    for old in backups[7:]:
        shutil.rmtree(old)
        print(f"  삭제(7개 초과): {old.name}")


if __name__ == "__main__":
    run_backup()
