Set WshShell = CreateObject("WScript.Shell")
WshShell.Run "cmd.exe /k ""cd /d """"C:\Users\Jayasri t\OneDrive\Pictures\querysense"""" && .venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8001""", 1, False
