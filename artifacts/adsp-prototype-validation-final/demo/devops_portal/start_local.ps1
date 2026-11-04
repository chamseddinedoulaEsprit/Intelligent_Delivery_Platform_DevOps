$ErrorActionPreference = 'Stop'
$portalRoot = $PSScriptRoot
$portalPython = Join-Path $portalRoot '.venv/Scripts/python.exe'
$portalManage = Join-Path $portalRoot 'manage.py'
if (-not (Test-Path -LiteralPath $portalPython)) { throw 'Create the virtual environment using README.md first.' }
# Read-only migration check. Applying a migration needs a reviewed decision.
& $portalPython -B $portalManage migrate --check
if ($LASTEXITCODE -ne 0) { throw 'Pending migrations: review and back up SQLite before applying them separately.' }
& $portalPython -B $portalManage check
if ($LASTEXITCODE -ne 0) { throw 'Django system check failed.' }
$portalSocket = New-Object System.Net.Sockets.TcpClient
try { $portalSocket.Connect('127.0.0.1', 8006); $portalInUse = $true } catch { $portalInUse = $false } finally { $portalSocket.Dispose() }
if ($portalInUse) { throw 'Port 8006 is already used. No second server started.' }
# The worker itself holds an OS lock; querying other processes is unnecessary.
Start-Process -FilePath $portalPython -ArgumentList ('"' + $portalManage + '" runserver 127.0.0.1:8006 --noreload') -WorkingDirectory $portalRoot -WindowStyle Hidden -RedirectStandardOutput (Join-Path $portalRoot 'runtime/server.out.log') -RedirectStandardError (Join-Path $portalRoot 'runtime/server.err.log')
Start-Process -FilePath $portalPython -ArgumentList ('"' + $portalManage + '" portal_worker') -WorkingDirectory $portalRoot -WindowStyle Hidden -RedirectStandardOutput (Join-Path $portalRoot 'runtime/worker.out.log') -RedirectStandardError (Join-Path $portalRoot 'runtime/worker.err.log')
Start-Process -FilePath $portalPython -ArgumentList ('"' + $portalManage + '" delivery_worker') -WorkingDirectory $portalRoot -WindowStyle Hidden -RedirectStandardOutput (Join-Path $portalRoot 'runtime/delivery-worker.out.log') -RedirectStandardError (Join-Path $portalRoot 'runtime/delivery-worker.err.log')
& $portalPython -B $portalManage check_local_readiness --network
if ($LASTEXITCODE -ne 0) { Write-Warning 'Some services or execution states need attention. No credentials are associated automatically.' }
Write-Output 'Local prototype: http://127.0.0.1:8006 ; logs: devops_portal/runtime/'
