# Démarre le portail de démonstration isolé (port 8010) et ses deux workers.
# Usage (PowerShell, depuis n'importe quel dossier) :
#   powershell -ExecutionPolicy Bypass -File artifacts\adsp-prototype-validation-final\start_demo.ps1
# Les clés (GEMINI_API_KEY, GH_T) sont lues dans vos variables utilisateur et ne sont jamais affichées.
# Le backend 8005 et Ollama ne sont pas lancés ici : le script vérifie seulement qu'ils répondent.

$ErrorActionPreference = 'Stop'
$root = Resolve-Path (Join-Path $PSScriptRoot '..\..')
$demo = Join-Path $PSScriptRoot 'demo\devops_portal'
$python = Join-Path $root 'devops_portal\.venv\Scripts\python.exe'

function Test-Url($url) {
    try { (Invoke-WebRequest -UseBasicParsing $url -TimeoutSec 4).StatusCode -eq 200 } catch { $false }
}

# 1. Arrêter une instance précédente (portail 8010 et workers de la démo uniquement).
Get-CimInstance Win32_Process -Filter "Name='python.exe'" |
    Where-Object { $_.CommandLine -match 'runserver 127\.0\.0\.1:8010|manage\.py (portal_worker|delivery_worker) --settings=portal\.demo_settings' } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -Confirm:$false }
Start-Sleep -Milliseconds 800

# 2. Environnement commun (valeurs des clés jamais écrites à l'écran).
foreach ($name in 'GEMINI_API_KEY', 'GH_T') {
    $value = [Environment]::GetEnvironmentVariable($name, 'User')
    if ($value) { Set-Item "env:$name" $value; "$name : présente" } else { "$name : absente (fonction associée inactive)" }
}
$env:PYTHONPATH = $root
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONIOENCODING = 'utf-8'
$env:DJANGO_SETTINGS_MODULE = 'portal.demo_settings'
$env:SSL_CERT_FILE = & $python -c "import certifi; print(certifi.where())"   # import GitHub (chaîne de certificats)

# 3. Workers (fenêtres cachées), puis portail dans sa propre fenêtre.
foreach ($worker in 'portal_worker', 'delivery_worker') {
    Start-Process -FilePath $python -ArgumentList '-B', 'manage.py', $worker, '--settings=portal.demo_settings' -WorkingDirectory $demo -WindowStyle Hidden
}
Start-Process -FilePath $python -ArgumentList '-B', (Join-Path $PSScriptRoot 'launch.py') -WorkingDirectory $root -WindowStyle Minimized

# 4. Vérifications.
$ready = $false
for ($i = 0; $i -lt 40 -and -not $ready; $i++) { Start-Sleep -Milliseconds 750; $ready = Test-Url 'http://127.0.0.1:8010/' }
"Portail 8010     : $(if ($ready) { 'OK' } else { 'ne répond pas' })"
$workers = @(Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -match 'manage\.py (portal_worker|delivery_worker)' })
"Workers          : $($workers.Count) processus"
"Backend 8005     : $(if (Test-Url 'http://127.0.0.1:8005/') { 'OK' } else { 'ne répond pas : démarrez-le avant la démo' })"
"Ollama 11434     : $(if (Test-Url 'http://127.0.0.1:11434/api/tags') { 'OK' } else { 'ne répond pas : démarrez Ollama (WSL)' })"
if ($ready) { 'Ouvrez http://127.0.0.1:8010/ (Ctrl+F5 la première fois).' }
