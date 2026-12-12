@echo off
rem Vinterholm - Privat seglingsanteckning site server (Flask/waitress :5000)
rem Started by Windows Task Scheduler task "KvallseglingSite" at boot.
cd /d C:\Users\tolja\Documents\kvallsegling-site
venv\Scripts\python.exe -X utf8 app.py >> site_service.log 2>&1