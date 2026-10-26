param([Parameter(Mandatory=$true)][string]$PlanFile)
$ErrorActionPreference = 'Stop'
$repositoryRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..')).TrimEnd('\')
$resolvedPlan = (Resolve-Path -LiteralPath $PlanFile).ProviderPath
if (-not $resolvedPlan.StartsWith($repositoryRoot + '\', [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Plan must be inside this repository'
}
$auditDirectory = Split-Path -Parent $resolvedPlan
$expectedPlanHash = (Get-Content -LiteralPath (Join-Path $auditDirectory 'plan.sha256') -Raw).Trim()
if ((Get-FileHash -LiteralPath $resolvedPlan -Algorithm SHA256).Hash -ne $expectedPlanHash) {
    throw 'Plan checksum mismatch'
}
$plan = Get-Content -LiteralPath $resolvedPlan -Raw | ConvertFrom-Json
if ($plan.repository -ne $repositoryRoot) { throw 'Plan belongs to a different repository' }
$resultPath = Join-Path $auditDirectory 'applied.json'
if (Test-Path -LiteralPath $resultPath) { throw 'Cleanup receipt already exists; no repeat' }
$diskVolume = [IO.DriveInfo]::new([IO.Path]::GetPathRoot($repositoryRoot))
$freeBefore = $diskVolume.AvailableFreeSpace
$records = [Collections.Generic.List[object]]::new()
$checkedTargets = [Collections.Generic.List[object]]::new()
try {
    # Check all surviving models and all deletion targets before any removal.
    foreach ($entry in @($plan.retained) + @($plan.remove)) {
        $absolute = [IO.Path]::GetFullPath([string]$entry.path)
        if (-not $absolute.StartsWith($repositoryRoot + '\', [StringComparison]::OrdinalIgnoreCase)) {
            throw "Target outside repository: $absolute"
        }
        $item = Get-Item -LiteralPath $absolute
        if ($item.PSIsContainer -or $item.Length -ne $entry.bytes) { throw "Size/type mismatch: $absolute" }
        if ((Get-FileHash -LiteralPath $absolute -Algorithm SHA256).Hash -ne $entry.sha256) {
            throw "File checksum mismatch: $absolute"
        }
    }
    foreach ($entry in $plan.remove) {
        $absolute = [IO.Path]::GetFullPath([string]$entry.path)
        $item = Get-Item -LiteralPath $absolute
        $checkedTargets.Add([pscustomobject]@{path=$absolute; bytes=$item.Length; modified=$item.LastWriteTimeUtc.Ticks})
    }
    foreach ($entry in $checkedTargets) {
        $item = Get-Item -LiteralPath $entry.path
        if ($item.Length -ne $entry.bytes -or $item.LastWriteTimeUtc.Ticks -ne $entry.modified) {
            throw "Target changed after verification: $($entry.path)"
        }
        # Individual, explicitly checked files only. No recursive deletion.
        Remove-Item -LiteralPath $entry.path -Force
        $records.Add([pscustomobject]@{path=$entry.path; bytes=$entry.bytes; deleted=$true})
        $records[$records.Count-1] | ConvertTo-Json -Compress | Add-Content -LiteralPath (Join-Path $auditDirectory 'deletions.jsonl') -Encoding UTF8
    }
    $receipt = [ordered]@{status='completed'; files_deleted=$records.Count;
        bytes_deleted=($records | Measure-Object -Property bytes -Sum).Sum;
        volume_free_before=$freeBefore; volume_free_after=$diskVolume.AvailableFreeSpace;
        retained_models=@($plan.retained.path); plan_sha256=$expectedPlanHash; records=@($records.ToArray())}
    $receipt | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $resultPath -Encoding UTF8
    ([pscustomobject]$receipt) | Select-Object status,files_deleted,bytes_deleted,volume_free_before,volume_free_after | ConvertTo-Json
} catch {
    [ordered]@{status='stopped'; error=$_.Exception.Message; deleted=@($records.ToArray())} |
        ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $auditDirectory 'failure.json') -Encoding UTF8
    throw
}
