@echo off
rem Vinterholm - Swedish Jul shop server (guest_preview :8767)
rem Started by Windows Task Scheduler task "VinterholmShop" at boot.
cd /d C:\Users\tolja\Desktop\nemoclaw
backend\venv312\Scripts\python.exe -X utf8 scripts\guest_preview.py >> vitrine_service.log 2>&1