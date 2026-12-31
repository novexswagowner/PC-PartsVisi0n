# Run from PowerShell. The backup is stored outside Git.
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true

Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
    $backup = (New-Item -ItemType Directory -Path "backups/$stamp").FullName
    $running = @(docker compose ps --status running --services)
    if ('postgres' -notin $running) {
        throw 'Start PostgreSQL before backing up MLflow.'
    }
    $activeServices = @(@('api', 'mlflow') | Where-Object { $_ -in $running })
    try {
        if ($activeServices.Count -gt 0) {
            docker compose stop $activeServices
        }
        docker compose exec -T postgres pg_dump -U mlflow -d mlflow -Fc -f /tmp/mlflow.dump
        docker compose cp postgres:/tmp/mlflow.dump "$backup/mlflow.dump"
        docker compose exec -T postgres rm /tmp/mlflow.dump
        docker compose run --rm --no-deps -v "${backup}:/backup" --entrypoint tar mlflow -czf /backup/mlartifacts.tar.gz -C /mlartifacts .
        $hashes = foreach ($name in @('mlflow.dump', 'mlartifacts.tar.gz')) {
            $hash = (Get-FileHash -LiteralPath (Join-Path $backup $name) -Algorithm SHA256).Hash.ToLowerInvariant()
            "$hash  $name"
        }
        ($hashes -join "`n") + "`n" | Set-Content -Encoding ascii -NoNewline (Join-Path $backup 'SHA256SUMS')
        Write-Output "Backup saved to $backup"
    }
    finally {
        if ($activeServices.Count -gt 0) {
            docker compose up -d $activeServices
        }
    }
}
finally {
    Pop-Location
}

