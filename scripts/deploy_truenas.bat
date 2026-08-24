@echo off
setlocal EnableExtensions DisableDelayedExpansion

set "HC_SSH_USER=truenas_admin"
set "HC_SSH_HOST=192.168.1.184"
set "HC_REMOTE_ROOT=/mnt/Data/hcheck"
set "HC_SCRIPT_DIR=%~dp0"
for %%I in ("%HC_SCRIPT_DIR%..") do set "HC_REPO_ROOT=%%~fI"

if "%~1"=="" (
    for /f %%I in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd-HHmmss"') do set "HC_VERSION=%%I"
) else (
    set "HC_VERSION=%~1"
)

set "HC_TARGET=%HC_SSH_USER%@%HC_SSH_HOST%"
set "HC_RELEASE_DIR=%HC_REPO_ROOT%\release"
set "HC_STATUS_FILE=%HC_RELEASE_DIR%\last-deploy-status.txt"
set "HC_ARCHIVE=%HC_RELEASE_DIR%\hcheck-%HC_VERSION%.tar.gz"
set "HC_CHECKSUM=%HC_ARCHIVE%.sha256"
set "HC_REMOTE_ARCHIVE=%HC_REMOTE_ROOT%/incoming/hcheck-%HC_VERSION%.tar.gz"

where powershell.exe >nul 2>&1 || (
    echo ERROR: powershell.exe was not found.
    exit /b 1
)
where ssh.exe >nul 2>&1 || (
    echo ERROR: OpenSSH ssh.exe was not found.
    exit /b 1
)
where scp.exe >nul 2>&1 || (
    echo ERROR: OpenSSH scp.exe was not found.
    exit /b 1
)

echo.
echo HCheck TrueNAS deployment
echo   Version : %HC_VERSION%
echo   Target  : %HC_TARGET%
echo   Root    : %HC_REMOTE_ROOT%
echo.

echo [1/4] Building and validating release package...
powershell -NoProfile -ExecutionPolicy Bypass -File "%HC_SCRIPT_DIR%build_truenas_release.ps1" -Version "%HC_VERSION%"
if errorlevel 1 goto :failed

>"%HC_STATUS_FILE%" echo status=awaiting-confirmation
>>"%HC_STATUS_FILE%" echo version=%HC_VERSION%
>>"%HC_STATUS_FILE%" echo target=%HC_TARGET%

if not exist "%HC_ARCHIVE%" (
    echo ERROR: Release archive was not created: %HC_ARCHIVE%
    goto :failed
)
if not exist "%HC_CHECKSUM%" (
    echo ERROR: Release checksum was not created: %HC_CHECKSUM%
    goto :failed
)

echo.
echo This will back up and deploy HCheck to %HC_TARGET%.
set "HC_CONFIRM="
set /p "HC_CONFIRM=Type DEPLOY to continue: "
if /I not "%HC_CONFIRM%"=="DEPLOY" (
    goto :cancelled
)

echo.
echo [2/4] Uploading release and trusted deployment scripts...
>"%HC_STATUS_FILE%" echo status=uploading
>>"%HC_STATUS_FILE%" echo version=%HC_VERSION%
>>"%HC_STATUS_FILE%" echo target=%HC_TARGET%
scp.exe "%HC_SCRIPT_DIR%deploy_truenas.sh" "%HC_SCRIPT_DIR%rollback_truenas.sh" "%HC_ARCHIVE%" "%HC_CHECKSUM%" "%HC_TARGET%:/tmp/"
if errorlevel 1 goto :failed

echo.
echo [3/4] Installing the trusted deployer on TrueNAS...
ssh.exe -t "%HC_TARGET%" "sudo install -d -o root -g root -m 700 %HC_REMOTE_ROOT%/bin %HC_REMOTE_ROOT%/incoming %HC_REMOTE_ROOT%/releases %HC_REMOTE_ROOT%/logs && sudo install -o root -g root -m 700 /tmp/deploy_truenas.sh %HC_REMOTE_ROOT%/bin/hcheck-deploy && sudo install -o root -g root -m 700 /tmp/rollback_truenas.sh %HC_REMOTE_ROOT%/bin/hcheck-rollback && sudo install -o root -g root -m 600 /tmp/hcheck-%HC_VERSION%.tar.gz %HC_REMOTE_ARCHIVE% && sudo install -o root -g root -m 600 /tmp/hcheck-%HC_VERSION%.tar.gz.sha256 %HC_REMOTE_ARCHIVE%.sha256"
if errorlevel 1 goto :failed

echo.
echo [4/4] Running backup, deployment, migrations, and health checks...
>"%HC_STATUS_FILE%" echo status=deploying
>>"%HC_STATUS_FILE%" echo version=%HC_VERSION%
>>"%HC_STATUS_FILE%" echo target=%HC_TARGET%
ssh.exe -t "%HC_TARGET%" "sudo %HC_REMOTE_ROOT%/bin/hcheck-deploy %HC_REMOTE_ARCHIVE% && rm -f /tmp/deploy_truenas.sh /tmp/rollback_truenas.sh /tmp/hcheck-%HC_VERSION%.tar.gz /tmp/hcheck-%HC_VERSION%.tar.gz.sha256"
if errorlevel 1 goto :failed

>"%HC_STATUS_FILE%" echo status=success
>>"%HC_STATUS_FILE%" echo version=%HC_VERSION%
>>"%HC_STATUS_FILE%" echo target=%HC_TARGET%
>>"%HC_STATUS_FILE%" echo url=https://hcheck.absolutehomes.online/

echo.
echo ============================================================
echo                 DEPLOYMENT SUCCESSFUL
echo ============================================================
echo Version : %HC_VERSION%
echo Target  : %HC_TARGET%
echo URL     : https://hcheck.absolutehomes.online/
echo Status  : %HC_STATUS_FILE%
echo ============================================================
echo.
echo This window will remain open until you press a key.
pause >nul
exit /b 0

:cancelled
>"%HC_STATUS_FILE%" echo status=cancelled
>>"%HC_STATUS_FILE%" echo version=%HC_VERSION%
>>"%HC_STATUS_FILE%" echo target=%HC_TARGET%
echo.
echo ============================================================
echo                  DEPLOYMENT CANCELLED
echo ============================================================
echo The validated release remains in:
echo %HC_RELEASE_DIR%
echo.
echo This window will remain open until you press a key.
pause >nul
exit /b 2

:failed
if not exist "%HC_RELEASE_DIR%" mkdir "%HC_RELEASE_DIR%" >nul 2>&1
>"%HC_STATUS_FILE%" echo status=failed-or-interrupted
>>"%HC_STATUS_FILE%" echo version=%HC_VERSION%
>>"%HC_STATUS_FILE%" echo target=%HC_TARGET%
echo.
echo ============================================================
echo              DEPLOYMENT FAILED OR INTERRUPTED
echo ============================================================
echo Review the error above. Do not run docker compose down -v.
echo Status file: %HC_STATUS_FILE%
echo.
echo This window will remain open until you press a key.
pause >nul
exit /b 1
