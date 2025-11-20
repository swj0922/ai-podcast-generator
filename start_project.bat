@echo off
start cmd /k "python backend\apps\api.py"
start cmd /k "cd frontend && npm start"