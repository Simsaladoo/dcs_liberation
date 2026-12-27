@ECHO OFF
REM Setup DCS dedicated server firewall rules (ports 10308/10309, TCP+UDP)
REM Run this on the dedicated server machine as Administrator.

powershell -ExecutionPolicy Bypass -File "%~dp0scripts\setup_dcs_server_firewall.ps1"

pause
