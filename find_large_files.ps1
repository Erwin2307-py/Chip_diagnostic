# Find large files and folders on C: drive
Write-Host "=== VHDX DATEIEN (WSL2/DOCKER) ===" -ForegroundColor Yellow

$vhdxFiles = Get-ChildItem -Path "C:\Users\ErwinSchimak\AppData\Local" -Filter "*.vhdx" -Recurse -ErrorAction SilentlyContinue
foreach ($f in $vhdxFiles) {
    $sizeGB = [math]::Round($f.Length / 1GB, 2)
    Write-Host "$sizeGB GB - $($f.FullName)"
}

Write-Host ""
Write-Host "=== GROSSE ORDNER IN APPDATA\LOCAL ===" -ForegroundColor Yellow

$folders = @(
    "C:\Users\ErwinSchimak\AppData\Local\Docker",
    "C:\Users\ErwinSchimak\AppData\Local\Packages",
    "C:\Users\ErwinSchimak\AppData\Local\Microsoft",
    "C:\Users\ErwinSchimak\AppData\Local\Temp",
    "C:\Users\ErwinSchimak\AppData\Local\Google",
    "C:\Users\ErwinSchimak\AppData\Local\npm-cache"
)

foreach ($folder in $folders) {
    if (Test-Path $folder) {
        $size = (Get-ChildItem $folder -Recurse -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum).Sum
        $sizeGB = [math]::Round($size / 1GB, 2)
        Write-Host "$sizeGB GB - $folder"
    }
}

Write-Host ""
Write-Host "=== GROSSE DATEIEN AUF C: (>500MB) ===" -ForegroundColor Yellow

Get-ChildItem -Path "C:\Users\ErwinSchimak" -Recurse -File -ErrorAction SilentlyContinue |
    Where-Object { $_.Length -gt 500MB } |
    Sort-Object Length -Descending |
    Select-Object -First 20 |
    ForEach-Object {
        $sizeGB = [math]::Round($_.Length / 1GB, 2)
        Write-Host "$sizeGB GB - $($_.FullName)"
    }

Write-Host ""
Write-Host "=== FESTPLATTEN ÜBERSICHT ===" -ForegroundColor Yellow
Get-PSDrive -PSProvider FileSystem | Select-Object Name, @{N='Used(GB)';E={[math]::Round($_.Used/1GB,2)}}, @{N='Free(GB)';E={[math]::Round($_.Free/1GB,2)}}
