$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$app = Join-Path $env:LOCALAPPDATA "V2Chrome"

function Ok($text) { Write-Host "      [OK] $text" -ForegroundColor Green }
function Step($n, $text) { Write-Host ""; Write-Host ("[{0,3}%] {1}" -f (($n - 1) * 20), $text) -ForegroundColor Cyan }

function Download($url, $file) {
  $res = [Net.HttpWebRequest]::Create($url).GetResponse()
  $total = $res.ContentLength
  $in = $res.GetResponseStream()
  $out = [IO.File]::Create($file)
  try {
    $buf = New-Object byte[] 65536
    $done = 0; $last = -1
    while (($n = $in.Read($buf, 0, $buf.Length)) -gt 0) {
      $out.Write($buf, 0, $n); $done += $n
      $pct = if ($total -gt 0) { [int][math]::Floor($done * 100 / $total) } else { 0 }
      if ($pct -ne $last) {
        Write-Host -NoNewline ("`r      Downloading: {0,3}%  ({1:N1} / {2:N1} MB)" -f $pct, ($done / 1MB), ($total / 1MB))
        $last = $pct
      }
    }
    Write-Host ""
    if ($total -gt 0 -and $done -ne $total) { throw "Download incomplete. Run again." }
  } finally { $out.Close(); $in.Close(); $res.Close() }
}

function Unzip($file, $dest) {
  Add-Type -AssemblyName System.IO.Compression.FileSystem
  $z = [IO.Compression.ZipFile]::OpenRead($file)
  try {
    $i = 0
    foreach ($e in $z.Entries) {
      if ($e.Name) { [IO.Compression.ZipFileExtensions]::ExtractToFile($e, (Join-Path $dest $e.Name), $true) }
      $i++
      Write-Host -NoNewline ("`r      Installing:  {0,3}%" -f [int][math]::Floor($i * 100 / $z.Entries.Count))
    }
    Write-Host ""
  } finally { $z.Dispose() }
}

function Find-Python {
  $list = @("py", "python")
  $list += Get-ChildItem "$env:LOCALAPPDATA\Programs\Python\Python3*\python.exe" -ErrorAction SilentlyContinue | ForEach-Object FullName
  foreach ($c in $list) {
    try {
      $exe = & $c -c "import sys; print(sys.executable) if sys.version_info >= (3,8) else None" 2>$null
      if ($exe -and (Test-Path $exe)) { return $exe }
    } catch {}
  }
}

try {
  Step 1 "Checking Google Chrome..."
  $key = "Microsoft\Windows\CurrentVersion\App Paths\chrome.exe"
  $chrome = foreach ($r in "HKLM:\SOFTWARE\$key", "HKCU:\SOFTWARE\$key") {
    if (Test-Path $r) { (Get-ItemProperty $r)."(default)" }
  }
  $chrome = @($chrome)[0]
  if (-not $chrome) { throw "Google Chrome is not installed. Install it and run again." }
  Ok "Chrome is already installed"

  Step 2 "Checking Python..."
  $python = Find-Python
  if ($python) { Ok "Python is already installed" }
  else {
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) { throw "Install Python from python.org and run again." }
    Write-Host "      Installing Python..."
    winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements
    $python = Find-Python
    if (-not $python) { throw "Python installation failed. Install it from python.org and run again." }
    Ok "Python installed successfully"
  }

  Step 3 "Copying files..."
  Get-Process xray -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "$app\*" } | Stop-Process -Force
  New-Item -ItemType Directory -Force $app | Out-Null
  Copy-Item "$PSScriptRoot\extension", "$PSScriptRoot\host" $app -Recurse -Force
  Ok "Files copied"

  Step 4 "Checking Xray..."
  Write-Host "      Source: official Xray-core repository"
  Write-Host "      https://github.com/XTLS/Xray-core"
  if (Test-Path "$app\host\xray.exe") { Ok "Xray is already installed" }
  else {
    $arch = if ($env:PROCESSOR_ARCHITECTURE -eq "ARM64") { "arm64-v8a" } else { "64" }
    $zip = "$env:TEMP\xray.zip"
    $url = "https://github.com/XTLS/Xray-core/releases/latest/download/Xray-windows-$arch.zip"
    Write-Host "      From: $url"
    Download $url $zip
    Unzip $zip "$app\host"
    Remove-Item $zip
    if (-not (Test-Path "$app\host\xray.exe")) { throw "xray.exe is missing (antivirus may have removed it)." }
    Ok "Xray installed successfully"
  }

  Step 5 "Registering..."
  & $python "$app\host\install.py" "efehfilgjfepekeofpckgphiblmpinnn"
  if ($LASTEXITCODE -ne 0) { throw "Registration failed." }
  Ok "Registered"
  Write-Host ""
  Write-Host "[100%] All requirements are ready." -ForegroundColor Green

  Set-Clipboard "$app\extension"
  Start-Process $chrome
  Write-Host ""
  Write-Host "DONE. One last step (Chrome does not allow doing it automatically):" -ForegroundColor Green
  Write-Host "  1. In Chrome, open:  chrome://extensions"
  Write-Host "  2. Turn on 'Developer mode' (top right)"
  Write-Host "  3. Click 'Load unpacked', press Ctrl+V in the folder box, press Enter"
} catch {
  Write-Host "ERROR: $_" -ForegroundColor Red
}
