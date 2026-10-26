$ErrorActionPreference = 'Stop'
$portalRoot = $PSScriptRoot
$portalPython = Join-Path $portalRoot '.venv/Scripts/python.exe'
$portalManage = Join-Path $portalRoot 'manage.py'
if (-not (Test-Path -LiteralPath $portalPython)) { throw 'Create the virtual environment using README.md first.' }
& $portalPython $portalManage migrate --noinput
if ($LASTEXITCODE -ne 0) { throw 'Migration failed' }
$portalSocket = New-Object System.Net.Sockets.TcpClient
try { $portalSocket.Connect('127.0.0.1', 8006); $portalInUse = $true } catch { $portalInUse = $false } finally { $portalSocket.Dispose() }
if ($portalInUse) { throw 'Port 8006 is already used. No second server started.' }
# The worker itself holds an OS lock; querying other processes is unnecessary.
Start-Process -FilePath $portalPython -ArgumentList ('"' + $portalManage + '" runserver 127.0.0.1:8006 --noreload') -WorkingDirectory $portalRoot -WindowStyle Hidden -RedirectStandardOutput (Join-Path $portalRoot 'runtime/server.out.log') -RedirectStandardError (Join-Path $portalRoot 'runtime/server.err.log')
Start-Process -FilePath $portalPython -ArgumentList ('"' + $portalManage + '" portal_worker') -WorkingDirectory $portalRoot -WindowStyle Hidden -RedirectStandardOutput (Join-Path $portalRoot 'runtime/worker.out.log') -RedirectStandardError (Join-Path $portalRoot 'runtime/worker.err.log')
Write-Output 'Local prototype: http://127.0.0.1:8006 ; logs: devops_portal/runtime/'
