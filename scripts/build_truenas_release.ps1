[CmdletBinding()]
param(
    [string]$Version = (Get-Date -Format "yyyyMMdd-HHmmss"),
    [string]$OutputDirectory = ""
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
if (-not $OutputDirectory) {
    $OutputDirectory = Join-Path $repoRoot "release"
}
if ($Version -notmatch '^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$') {
    throw "Version must contain only letters, numbers, dot, underscore, and dash (max 64 characters)."
}

$tarCommand = Get-Command tar.exe -ErrorAction SilentlyContinue
if (-not $tarCommand) {
    $tarCommand = Get-Command tar -ErrorAction Stop
}

$allowedRootFiles = @(
    ".env.production.example",
    ".env.truenas.example",
    "DEPLOYMENT.md",
    "SECURITY.md",
    "docker-compose.production.yml",
    "docker-compose.truenas.yml"
)
$allowedDirectories = @("backend", "backup", "frontend", "scripts")
$deniedDirectoryNames = @(
    ".git", ".github", ".idea", ".vscode", "__pycache__", "dist",
    "node_modules", "private_uploads", "private_uploads_staging", "secrets",
    "tls", "venv"
)

function Test-DeniedReleasePath {
    param([Parameter(Mandatory)][string]$RelativePath)

    $normalized = $RelativePath.Replace('\', '/')
    $segments = $normalized.Split('/', [System.StringSplitOptions]::RemoveEmptyEntries)
    foreach ($segment in $segments) {
        if ($deniedDirectoryNames -contains $segment) { return $true }
    }

    $name = [System.IO.Path]::GetFileName($normalized)
    if ($name -eq ".env" -or ($name.StartsWith(".env.") -and -not $name.EndsWith(".example"))) {
        return $true
    }
    if ($name -match '\.(pyc|pyo|dump|bak|sqlite|db)$') { return $true }
    if ($name -match '\.(pem|key|p12|pfx)$') { return $true }
    if ($name -match '\.tar\.gz$') { return $true }
    return $false
}

function Get-Sha256Hex {
    param([Parameter(Mandatory)][string]$LiteralPath)

    $sha256 = [System.Security.Cryptography.SHA256]::Create()
    $stream = [System.IO.File]::OpenRead($LiteralPath)
    try {
        $bytes = $sha256.ComputeHash($stream)
        return ([System.BitConverter]::ToString($bytes)).Replace("-", "").ToLowerInvariant()
    }
    finally {
        $stream.Dispose()
        $sha256.Dispose()
    }
}

$tempBase = [System.IO.Path]::GetTempPath()
$tempRoot = Join-Path $tempBase ("hcheck-release-" + [guid]::NewGuid().ToString("N"))
$stageRoot = Join-Path $tempRoot "hcheck-release"

try {
    New-Item -ItemType Directory -Path $stageRoot -Force | Out-Null
    New-Item -ItemType Directory -Path $OutputDirectory -Force | Out-Null

    foreach ($file in $allowedRootFiles) {
        $source = Join-Path $repoRoot $file
        if (-not (Test-Path -LiteralPath $source -PathType Leaf)) {
            throw "Required release file is missing: $file"
        }
        Copy-Item -LiteralPath $source -Destination (Join-Path $stageRoot $file)
    }

    foreach ($directory in $allowedDirectories) {
        $sourceRoot = Join-Path $repoRoot $directory
        if (-not (Test-Path -LiteralPath $sourceRoot -PathType Container)) {
            throw "Required release directory is missing: $directory"
        }

        Get-ChildItem -LiteralPath $sourceRoot -Recurse -File -Force | ForEach-Object {
            $relativeInside = $_.FullName.Substring($sourceRoot.Length).TrimStart('\', '/')
            $relative = "$directory/$($relativeInside.Replace('\', '/'))"
            if (-not (Test-DeniedReleasePath -RelativePath $relative)) {
                $destination = Join-Path $stageRoot $relative
                New-Item -ItemType Directory -Path (Split-Path $destination -Parent) -Force | Out-Null
                Copy-Item -LiteralPath $_.FullName -Destination $destination
            }
        }
    }

    $knownSecretValues = @()
    $localSecretsDirectory = Join-Path $repoRoot "secrets"
    if (Test-Path -LiteralPath $localSecretsDirectory -PathType Container) {
        Get-ChildItem -LiteralPath $localSecretsDirectory -File -Force | ForEach-Object {
            $value = (Get-Content -LiteralPath $_.FullName -Raw).Trim()
            if ($value.Length -ge 8) { $knownSecretValues += $value }
        }
    }
    if ($knownSecretValues.Count -gt 0) {
        Get-ChildItem -LiteralPath $stageRoot -Recurse -File | ForEach-Object {
            $content = Get-Content -LiteralPath $_.FullName -Raw -ErrorAction SilentlyContinue
            if ($null -ne $content) {
                foreach ($secretValue in $knownSecretValues) {
                    if ($content.Contains($secretValue)) {
                        $relative = $_.FullName.Substring($stageRoot.Length + 1)
                        throw "A known local secret was detected in release file: $relative"
                    }
                }
            }
        }
    }

    $metadata = @(
        "version=$Version"
        "created_utc=$([DateTime]::UtcNow.ToString('yyyy-MM-ddTHH:mm:ssZ'))"
        "format=1"
    )
    $ascii = New-Object System.Text.ASCIIEncoding
    [System.IO.File]::WriteAllText(
        (Join-Path $stageRoot "RELEASE-METADATA"),
        (($metadata -join "`n") + "`n"),
        $ascii
    )

    $manifestLines = Get-ChildItem -LiteralPath $stageRoot -Recurse -File | Where-Object {
        $_.Name -ne "RELEASE-MANIFEST.sha256"
    } | Sort-Object FullName | ForEach-Object {
        $relative = $_.FullName.Substring($stageRoot.Length + 1).Replace('\', '/')
        $hash = Get-Sha256Hex -LiteralPath $_.FullName
        "$hash  $relative"
    }
    [System.IO.File]::WriteAllText(
        (Join-Path $stageRoot "RELEASE-MANIFEST.sha256"),
        (($manifestLines -join "`n") + "`n"),
        $ascii
    )

    $archiveName = "hcheck-$Version.tar.gz"
    $archivePath = Join-Path (Resolve-Path $OutputDirectory).Path $archiveName
    if (Test-Path -LiteralPath $archivePath) {
        throw "Release already exists: $archivePath"
    }

    & $tarCommand.Source -czf $archivePath -C $tempRoot "hcheck-release"
    if ($LASTEXITCODE -ne 0) { throw "tar failed with exit code $LASTEXITCODE" }

    $archiveHash = Get-Sha256Hex -LiteralPath $archivePath
    $checksumPath = "$archivePath.sha256"
    Set-Content -LiteralPath $checksumPath -Value "$archiveHash  $archiveName" -Encoding ascii

    Write-Host "Release created safely:"
    Write-Host "  $archivePath"
    Write-Host "  $checksumPath"
    Write-Host "Files: $($manifestLines.Count)"
}
finally {
    if (Test-Path -LiteralPath $tempRoot) {
        Remove-Item -LiteralPath $tempRoot -Recurse -Force
    }
}
