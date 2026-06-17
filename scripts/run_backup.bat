@echo off
:: Windows 작업 스케줄러용 배치파일
:: 작업 스케줄러에서 "트리거: 매일 23:00" 으로 등록
cd /d C:\Users\User\Desktop\Claude\Poland_ERP
python scripts\backup.py >> logs\backup.log 2>&1
