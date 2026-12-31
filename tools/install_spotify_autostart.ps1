# Creates a Startup-folder shortcut that runs the SmallTV Spotify bridge at logon,
# without a console window (pythonw). Remove the shortcut to undo.
$cmd = Get-Command pythonw.exe -ErrorAction SilentlyContinue
$pyw = if ($cmd) { $cmd.Source } else { Join-Path $env:LOCALAPPDATA "Programs\Python\Python312\pythonw.exe" }
if (-not (Test-Path $pyw)) { throw "pythonw.exe not found: install Python 3 or put it on PATH" }
$script = Join-Path $PSScriptRoot "smalltv_spotify.py"
$startup = [Environment]::GetFolderPath("Startup")
$lnk = Join-Path $startup "SmallTV Spotify.lnk"

$sh = New-Object -ComObject WScript.Shell
$s = $sh.CreateShortcut($lnk)
$s.TargetPath = $pyw
$s.Arguments = "`"$script`""
$s.WorkingDirectory = Split-Path $PSScriptRoot
$s.WindowStyle = 7
$s.Description = "SmallTV now-playing bridge for Spotify"
$s.Save()
Write-Output "Shortcut: $lnk"

# Start it now too, unless one is already running.
$running = Get-CimInstance Win32_Process -Filter "Name='pythonw.exe'" |
    Where-Object { $_.CommandLine -like "*smalltv_spotify.py*" }
if ($running) { Write-Output "Bridge already running (PID $($running.ProcessId))" }
else {
    $p = Start-Process -FilePath $pyw -ArgumentList "`"$script`"" -WorkingDirectory (Split-Path $PSScriptRoot) -PassThru
    Write-Output "Bridge started (PID $($p.Id))"
}
