@echo off
chcp 65001 >nul
title AlExecutor
where py >nul 2>nul && (py -3 AlExecutor.py --demo %* & goto son)
python AlExecutor.py --demo %*
:son
pause
