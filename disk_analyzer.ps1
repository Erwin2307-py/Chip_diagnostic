# Disk Space Analyzer - Find where 439 GB are used
Write-Host "=== LAUFWERK C: VOLLSTÄNDIGE ANALYSE ===" -ForegroundColor Yellow
Write-Host ""

# Main folders on C:
$mainFolders = @(
    "C:\Users",
    "C:\Windows",
    "C:\Program Files",
    "C:\Program Files (x86)",
    "C:\ProgramData",
    "C:\IDAT_Data",
    "C:\SNP_Analysis"
)

Write-Host "=== HAUPT-ORDNER AUF C: ===" -ForegroundColor Cyan
foreach ($folder in $mainFolders) {
    if (Test-Path $folder) {
        try {
            $size = (Get-ChildItem $folder -Recurse -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum -ErrorAction SilentlyContinue).Sum
            $sizeGB = [math]::Round($size / 1GB, 2)
            Write-Host "$sizeGB GB - $folder"
        } catch {
            Write-Host "? GB - $folder (Zugriff verweigert)"
        }
    }
}

Write-Host ""
Write-Host "=== BENUTZER-ORDNER ===" -ForegroundColor Cyan

# User folders
$userFolders = @(
    "C:\Users\ErwinSchimak\OneDrive - Novogenia GmbH (1)",
    "C:\Users\ErwinSchimak\AppData",
    "C:\Users\ErwinSchimak\Desktop",
    "C:\Users\ErwinSchimak\Downloads",
    "C:\Users\ErwinSchimak\Documents"
)

foreach ($folder in $userFolders) {
    if (Test-Path $folder) {
        try {
            $size = (Get-ChildItem $folder -Recurse -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum -ErrorAction SilentlyContinue).Sum
            $sizeGB = [math]::Round($size / 1GB, 2)
            Write-Host "$sizeGB GB - $folder"
        } catch {
            Write-Host "? GB - $folder (Zugriff verweigert)"
        }
    }
}

Write-Host ""
Write-Host "=== IDAT DATEN ORDNER ===" -ForegroundColor Cyan

# Check for IDAT data folders
$idatFolders = Get-ChildItem "C:\" -Directory -ErrorAction SilentlyContinue | Where-Object { $_.Name -match "IDAT|SNP|Data|Daten" }
foreach ($folder in $idatFolders) {
    try {
        $size = (Get-ChildItem $folder.FullName -Recurse -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum -ErrorAction SilentlyContinue).Sum
        $sizeGB = [math]::Round($size / 1GB, 2)
        Write-Host "$sizeGB GB - $($folder.FullName)"
    } catch {}
}

Write-Host ""
Write-Host "=== FESTPLATTEN-ZUSAMMENFASSUNG ===" -ForegroundColor Green
Get-PSDrive -PSProvider FileSystem | Select-Object Name, @{N='Used(GB)';E={[math]::Round($_.Used/1GB,2)}}, @{N='Free(GB)';E={[math]::Round($_.Free/1GB,2)}}, @{N='Total(GB)';E={[math]::Round(($_.Used+$_.Free)/1GB,2)}}
