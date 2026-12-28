@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo 正在启动 华文小助手 v2.0 ...
python -m streamlit run app.py
pause
