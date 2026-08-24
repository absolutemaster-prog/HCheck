$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$workspace = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$trivyImage = "aquasec/trivy:0.74.0"
$dbRepository = "ghcr.io/aquasecurity/trivy-db:2"
$images = @(
    @{ Name = "hcheck-backend:validation"; Context = "backend" },
    @{ Name = "hcheck-web:validation"; Context = "frontend" },
    @{ Name = "hcheck-backup:validation"; Context = "backup" }
)

Push-Location $workspace
try {
    foreach ($image in $images) {
        & docker build -t $image.Name $image.Context
        if ($LASTEXITCODE -ne 0) {
            throw "Unable to build $($image.Name)"
        }
    }

    foreach ($image in $images) {
        & docker run --rm `
            -v /var/run/docker.sock:/var/run/docker.sock `
            -v hcheck-trivy-cache:/root/.cache/ `
            $trivyImage image `
            --db-repository $dbRepository `
            --scanners vuln `
            --exit-code 1 `
            --ignore-unfixed `
            --severity HIGH,CRITICAL `
            $image.Name
        if ($LASTEXITCODE -ne 0) {
            throw "Security scan failed for $($image.Name)"
        }
    }

    Write-Output "CONTAINER_SECURITY_SCANS=PASS"
}
finally {
    Pop-Location
}
