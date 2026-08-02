$targetDir = "F:\Canon 5D2"

if (Test-Path $targetDir) {
    Write-Host "Purging F:\Canon 5D2..."
    
    Get-ChildItem -Path $targetDir -Recurse -Force -ErrorAction SilentlyContinue | ForEach-Object {
        try {
            $_.Attributes = 'Normal'
        } catch {}
    }

    Get-ChildItem -Path $targetDir -Recurse -File -Force -ErrorAction SilentlyContinue | ForEach-Object {
        try {
            Remove-Item -LiteralPath $_.FullName -Force -ErrorAction SilentlyContinue
        } catch {}
    }

    try {
        Remove-Item -LiteralPath $targetDir -Recurse -Force -ErrorAction SilentlyContinue
    } catch {}

    if (Test-Path $targetDir) {
        Write-Host "STILL_EXISTS"
    } else {
        Write-Host "SUCCESSFULLY_REMOVED"
    }
} else {
    Write-Host "ALREADY_REMOVED"
}
