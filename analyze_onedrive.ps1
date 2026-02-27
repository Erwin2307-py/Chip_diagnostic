# OneDrive Folder Size Analyzer
Write-Host "=== ONEDRIVE ORDNER ANALYSE ===" -ForegroundColor Yellow

$folders = @(
    "C:\Users\ErwinSchimak\OneDrive - Novogenia GmbH",
    "C:\Users\ErwinSchimak\OneDrive - Novogenia GmbH (1)",
    "C:\Users\ErwinSchimak\Novogenia GmbH",
    "C:\Users\ErwinSchimak\Novogenia",
    "C:\Users\ErwinSchimak\OneDrive"
)

foreach ($folder in $folders) {
    if (Test-Path $folder) {
        Write-Host "Berechne: $folder ..." -NoNewline
        try {
            $size = (Get-ChildItem $folder -Recurse -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum -ErrorAction SilentlyContinue).Sum
            $sizeGB = [math]::Round($size / 1GB, 2)
            Write-Host "`r$sizeGB GB - $folder                           "
        } catch {
            Write-Host "`r? GB - $folder (Zugriff verweigert)"
        }
    } else {
        Write-Host "NICHT VORHANDEN - $folder"
    }
}

Write-Host ""
Write-Host "=== WINDOWS/SYSTEM ORDNER ===" -ForegroundColor Yellow

$systemFolders = @(
    "C:\Windows",
    "C:\Windows\WinSxS",
    "C:\Windows\Installer",
    "C:\Windows\Temp",
    "C:\Program Files",
    "C:\Program Files (x86)",
    "C:\ProgramData"
)

foreach ($folder in $systemFolders) {
    if (Test-Path $folder) {
        Write-Host "Berechne: $folder ..." -NoNewline
        try {
            $size = (Get-ChildItem $folder -Recurse -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum -ErrorAction SilentlyContinue).Sum
            $sizeGB = [math]::Round($size / 1GB, 2)
            Write-Host "`r$sizeGB GB - $folder                           "
        } catch {
            Write-Host "`r? GB - $folder (Zugriff verweigert)"
        }
    }
}

Write-Host ""
Write-Host "=== ZUSAMMENFASSUNG ===" -ForegroundColor Green
Get-PSDrive -PSProvider FileSystem | Select-Object Name, @{N='Used(GB)';E={[math]::Round($_.Used/1GB,2)}}, @{N='Free(GB)';E={[math]::Round($_.Free/1GB,2)}}, @{N='Total(GB)';E={[math]::Round(($_.Used+$_.Free)/1GB,2)}}
