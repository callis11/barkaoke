# Changes the karaoke PC picks up automatically (runs once each time pc-version.txt changes, as SYSTEM).
# Every step is safe to repeat. Log: C:\ProgramData\karaoke\update.log
# home: callis11/barkaoke  (github.com/callis11/barkaoke, folder karaoke-pc; it lived in callis11/bar-ticker until
# Dec 12, 2026. The old place's apply.ps1 looks for the words on the line above before it hands over.)
$ErrorActionPreference = "Continue"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$K = "C:\ProgramData\karaoke"
New-Item -ItemType Directory -Force $K | Out-Null
# ---- an update never cuts a singer off, or a batch of songs half way (Dec 14, 2026) ----
# Putting a new version in restarts the player. So while somebody's song is playing or waiting in line (the open
# mic's own songs don't count), or the PC is lining up a batch of songs, this run stops right here, before it changes
# anything: sync.ps1 logs the reason and tries again at its next 15-minute check. After 3 hours of waiting it goes
# ahead anyway. The "Update Karaoke" button means "now": it leaves update-now.txt, and then there is no waiting.
$waitFile = "$K\update-waiting.txt"
$busy = ""
if (Test-Path "$K\update-now.txt") {
  Remove-Item "$K\update-now.txt" -Force -ErrorAction SilentlyContinue
} else {
  try {
    $st = Invoke-RestMethod "http://127.0.0.1:5555/api/state" -TimeoutSec 4
    if (($st.now -and -not $st.now.open_mic) -or ($st.queue -and @($st.queue).Count -gt 0)) { $busy = "someone is singing" }
  } catch { }
  if (-not $busy) {
    try {
      $inf = Invoke-RestMethod "http://127.0.0.1:5555/api/info" -TimeoutSec 8
      if ($inf.prep -and $inf.prep.running) { $busy = "a batch of songs is being lined up" }
    } catch { }
  }
}
if ($busy) {
  $since = Get-Date
  try {
    if (Test-Path $waitFile) { $since = [datetime]((Get-Content $waitFile -Raw).Trim()) }
    else { Set-Content $waitFile (Get-Date -Format s) }
  } catch { Set-Content $waitFile (Get-Date -Format s) }
  if (((Get-Date) - $since).TotalHours -lt 3) {
    throw "waiting, $busy. This update goes in at the first 15-minute check that finds the PC free (or after 3 hours)."
  }
  Write-Host "apply: waited 3 hours ($busy), going ahead"
}
Remove-Item $waitFile -Force -ErrorAction SilentlyContinue

# ---- every file comes from one exact commit, never a stale copy (Dec 15, 2026) ----
# raw.githubusercontent.com keeps handing out the OLD copy of a file for up to 5 minutes after a push, and the "?t="
# on the address doesn't stop that: version 128 went in 2 minutes after it was pushed and the PC got 127's player with
# 128's number on it. A file asked for by its commit's id is never stale. So: ask GitHub which commit main is at, and
# take every file of this home from that commit. If GitHub won't say (offline, asked too often), it is main as before.
$REF = "main"
try {
  $sha = "$((Invoke-RestMethod "https://api.github.com/repos/callis11/barkaoke/git/ref/heads/main" -UserAgent "karaoke-pc" -UseBasicParsing -TimeoutSec 20).object.sha)".Trim()
  if ($sha -match '^[0-9a-f]{40}$') { $REF = $sha }
} catch { }
Write-Host "apply: this home's files come from $REF"
function Get-File($url, $out) {   # a file that's in use is skipped (logged), never stops the whole update
  Write-Host "download $url"
  try { Invoke-WebRequest $url -OutFile $out -UseBasicParsing -ErrorAction Stop }
  catch { Write-Host "  skipped (in use or offline): $($_.Exception.Message)" } }

Write-Host "apply: the 15-minute update check (sync.ps1) is this home's (home: callis11/barkaoke)"
# apply.ps1 never used to touch sync.ps1. It does now, so the check can be moved or improved from here. The new
# file is only put in place when it can be read, names this home and has no mistake PowerShell can see; the one
# that was there on the day of the move is kept as sync-before-move.ps1.
try {
  $newSync = "$(Invoke-RestMethod "https://raw.githubusercontent.com/callis11/barkaoke/$REF/karaoke-pc/sync.ps1?t=$(Get-Date -Format yyyyMMddHHmm)" -UseBasicParsing -TimeoutSec 30)"
  $syncMistakes = $null
  $syncTokens = $null
  [void][System.Management.Automation.Language.Parser]::ParseInput($newSync, [ref]$syncTokens, [ref]$syncMistakes)
  if ($newSync.Length -lt 800 -or $newSync -notmatch "callis11/barkaoke/main/karaoke-pc" -or ($syncMistakes -and $syncMistakes.Count -gt 0)) {
    Write-Host "  sync.ps1 from the home doesn't look right ($($newSync.Length) characters): left as it was"
    Add-Content "$K\update.log" "$(Get-Date -Format s)   sync.ps1 from callis11/barkaoke doesn't look right ($($newSync.Length) characters): left as it was"
  } else {
    $curSync = if (Test-Path "$K\sync.ps1") { "$(Get-Content "$K\sync.ps1" -Raw)" } else { "" }
    if (($curSync -replace "\s", "") -eq ($newSync -replace "\s", "")) {
      Write-Host "  sync.ps1 is already this one"
    } else {
      if ($curSync -and -not (Test-Path "$K\sync-before-move.ps1")) { Copy-Item "$K\sync.ps1" "$K\sync-before-move.ps1" -Force }
      Set-Content "$K\sync.ps1" $newSync -Encoding ASCII
      Write-Host "  sync.ps1 replaced: this PC now checks github.com/callis11/barkaoke for updates"
      Add-Content "$K\update.log" "$(Get-Date -Format s)   sync.ps1 replaced: this PC now checks github.com/callis11/barkaoke for updates (the old one is kept as sync-before-move.ps1)"
    }
  }
} catch {
  Write-Host "  sync.ps1 left as it was: $($_.Exception.Message)"
  try { Add-Content "$K\update.log" "$(Get-Date -Format s)   sync.ps1 left as it was: $($_.Exception.Message)" } catch { }
}

Write-Host "apply: basics"
powercfg /change standby-timeout-ac 0
powercfg /change monitor-timeout-ac 0
# Version 91: these three hold on ANY network setting (Private or Public), for devices on the home network only
# (-RemoteAddress LocalSubnet). They used to be Private/Domain only: on Dec 11 Windows had this PC's network set to
# Public and silently dropped everything asking the word finder (the app's report cards hung, the helper on the
# gaming PC couldn't call in). The new rule is made first and the old one removed after, so a failure leaves the
# old rule in place.
# Version 99: the same for the two doors phones use (80 the front door, 8080 the pages this PC serves when there is
# no ticker). Andrew wants to take the PC to a friend's house: Windows sets a new Wi-Fi to Public, where the old
# Private/Domain rules kept every phone out. Andrew said yes on Dec 12.
try { Get-NetConnectionProfile | ForEach-Object { Write-Host "  network '$($_.Name)' is set to $($_.NetworkCategory)" } } catch { }
foreach ($r in @(@{n="PiKaraoke"; p=5555}, @{n="Karaoke word finder"; p=5556}, @{n="Karaoke Spotify words"; p=5557},
                 @{n="Karaoke front door"; p=80}, @{n="Karaoke stand-in apps"; p=8080})) {
  try {
    $old = @(Get-NetFirewallRule -DisplayName $r.n -ErrorAction SilentlyContinue)
    New-NetFirewallRule -DisplayName $r.n -Direction Inbound -Protocol TCP -LocalPort $r.p -Action Allow -Profile Any -RemoteAddress LocalSubnet -ErrorAction Stop | Out-Null
    foreach ($o in $old) { Remove-NetFirewallRule -Name $o.Name -ErrorAction SilentlyContinue }
    Write-Host "  firewall: '$($r.n)' (port $($r.p)) allowed on any network setting, for devices on the same network only"
  } catch { Write-Host "  firewall: '$($r.n)' left as it was: $($_.Exception.Message)" } }
# Version 100: what the firewall looks like now, written to a file. update.log doesn't keep what this script
# prints and nobody has a PowerShell window on this PC from afar, so until now a rule change could not be confirmed.
# The player shows the file at http://localhost:5555/api/standin?test=1 ("firewall").
try {
  $fw = @()
  foreach ($fwName in @("PiKaraoke", "Karaoke word finder", "Karaoke Spotify words", "Karaoke front door", "Karaoke stand-in apps")) {
    $fwFound = @(Get-NetFirewallRule -DisplayName $fwName -ErrorAction SilentlyContinue)
    if ($fwFound.Count -eq 0) { $fw += "$fwName | NO RULE" }
    foreach ($fwRule in $fwFound) {
      $fwFrom = @(($fwRule | Get-NetFirewallAddressFilter).RemoteAddress) -join ","
      $fwPort = @(($fwRule | Get-NetFirewallPortFilter).LocalPort) -join ","
      $fw += "$fwName | port $fwPort | network setting: $($fwRule.Profile) | from: $fwFrom | on: $($fwRule.Enabled)"
    }
  }
  foreach ($fwNet in @(Get-NetConnectionProfile)) { $fw += "this PC's network '$($fwNet.Name)' is set to $($fwNet.NetworkCategory)" }
  $fw += "written $(Get-Date -Format s)"
  Set-Content "$K\firewall.txt" $fw -Encoding ASCII
} catch { Write-Host "  firewall.txt not written: $($_.Exception.Message)" }

# Version 106: two kinds of PC don't get the heavy word tools.
#   $travel: a travelling player (C:\ProgramData\karaoke\travel.json, made by setup-travel.ps1). Its songs and words
#            come from the karaoke PC at home (TRAVEL.md): it needs the player, the pages and the downloader only.
#   $small:  under 6 GB of memory (the old Atom mini PC has 4). Voice timing needs more than that and 1.7 GB of a
#            small drive. Such a PC still reads words off karaoke videos, as it did before voice timing existed.
$travel = Test-Path "$K\travel.json"
$small = $travel
try { if ((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory -lt 6000000000) { $small = $true } } catch { }
if ($travel) { Write-Host "apply: this PC is a TRAVELLING player: songs and words come from the karaoke PC at home" } elseif ($small) { Write-Host "apply: under 6 GB of memory: voice timing is not installed on this PC" }

Write-Host "apply: Python"
$py = "C:\Program Files\Python312\python.exe"
if (-not (Test-Path $py)) {
  Get-File "https://www.python.org/ftp/python/3.12.8/python-3.12.8-amd64.exe" "$K\python-setup.exe"
  Start-Process "$K\python-setup.exe" -ArgumentList "/quiet InstallAllUsers=1 PrependPath=1 Include_test=0" -Wait
}
& $py -m pip install --quiet --upgrade pillow vosk segno pycaw 2>&1 | Out-String | Write-Host   # (pycaw: this PC's sound output and volume, for the admin page)
# Windows' own OCR for the word finder (much quicker than Tesseract on short lines); it's tested against Tesseract first
& $py -m pip install --quiet --upgrade winrt-runtime winrt-Windows.Media.Ocr winrt-Windows.Globalization winrt-Windows.Storage winrt-Windows.Storage.Streams winrt-Windows.Graphics.Imaging winrt-Windows.Foundation winrt-Windows.Foundation.Collections 2>&1 | Out-String | Write-Host
# English OCR pack: checked once (Windows' installer can sit waiting for a restart, so it gets 5 minutes, then we move on)
$ocrDone = "C:\ProgramData\karaoke\ocr-lang.done"
if (-not (Test-Path $ocrDone)) {
  $j = Start-Job {
    $n = "Language.OCR~~~en-US~0.0.1.0"
    if ((Get-WindowsCapability -Online -Name $n).State -ne "Installed") { Add-WindowsCapability -Online -Name $n | Out-Null }
    (Get-WindowsCapability -Online -Name $n).State }
  if (Wait-Job $j -Timeout 300) {
    $st = "$(Receive-Job $j)"
    Write-Host "OCR language: $st"
    if ($st -match "Installed") { Set-Content $ocrDone "ok" }
  } else { Stop-Job $j; Write-Host "OCR language: still installing (needs a restart?); will check next update" }
  Remove-Job $j -Force -ErrorAction SilentlyContinue
}

Write-Host "apply: Tesseract (reads the words off the video)"
$tess = "C:\Program Files\Tesseract-OCR\tesseract.exe"
if (-not (Test-Path $tess)) {
  Get-File "https://github.com/UB-Mannheim/tesseract/releases/download/v5.4.0.20240606/tesseract-ocr-w64-setup-5.4.0.20240606.exe" "$K\tesseract-setup.exe"
  Start-Process "$K\tesseract-setup.exe" -ArgumentList "/S" -Wait
}


Write-Host "apply: ffmpeg"
$ff = Get-ChildItem "$K\ffmpeg\*\bin\ffmpeg.exe" -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $ff) {
  Get-File "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip" "$K\ffmpeg.zip"
  Expand-Archive "$K\ffmpeg.zip" -DestinationPath "$K\ffmpeg" -Force
  $ff = Get-ChildItem "$K\ffmpeg\*\bin\ffmpeg.exe" | Select-Object -First 1
}

Write-Host "apply: voice timing (takes the music away, lines the lyrics up with the singer; overnight, testing only)"
# about 1.5 GB, one time. If any of it fails the word finder just carries on without it (it says so on /status?voice=1).
$needVoice = $false
if ($small) { Write-Host "  not on this PC (travelling, or under 6 GB of memory)" } else { & $py -c "import torch, demucs, transformers" 2>$null; $needVoice = ($LASTEXITCODE -ne 0) }
if ($needVoice) {
  & $py -m pip install --quiet torch==2.5.1 torchaudio==2.5.1 --index-url https://download.pytorch.org/whl/cpu 2>&1 | Out-String | Write-Host
  & $py -m pip install --quiet demucs==4.0.1 transformers==4.46.3 numpy 2>&1 | Out-String | Write-Host
  & $py -c "import torch, demucs, transformers; print('voice timing: installed, torch', torch.__version__)" 2>&1 | Out-String | Write-Host
}
Get-File "https://raw.githubusercontent.com/callis11/barkaoke/$REF/karaoke-pc/voicealign.py?t=$(Get-Date -Format yyyyMMddHHmm)" "$K\voicealign.py"

Write-Host "apply: fast voice timing (the same job in seconds: a lighter separator and a model made for sung lyrics)"
# two small packages (how words are said) and about 200 MB of models from GitHub, one time. If any of it fails the word
# finder carries on without it and says so on /status?voice=1 (voice.fast.off).
$needFast = $false
if ($small) { Write-Host "  not on this PC (travelling, or under 6 GB of memory)" } else { & $py -c "import cmudict, importlib.util as u, sys; sys.exit(0 if u.find_spec('g2p_en') else 1)" 2>$null; $needFast = ($LASTEXITCODE -ne 0) }
if ($needFast) {
  & $py -m pip install --quiet cmudict==1.1.3 2>&1 | Out-String | Write-Host
  & $py -m pip install --quiet --no-deps g2p_en==2.1.0 2>&1 | Out-String | Write-Host
}
Get-File "https://raw.githubusercontent.com/callis11/barkaoke/$REF/karaoke-pc/fastvoice.py?t=$(Get-Date -Format yyyyMMddHHmm)" "$K\fastvoice.py"
if (-not $small) { & $py "$K\fastvoice.py" --fetch "$K\models" 2>&1 | Out-String | Write-Host }

Write-Host "apply: word finder"
Get-File "https://raw.githubusercontent.com/callis11/barkaoke/$REF/karaoke-pc/wordfinder.py?t=$(Get-Date -Format yyyyMMddHHmm)" "$K\wordfinder.py"
@{ ffmpeg = "$($ff.FullName)"; tesseract = $tess } | ConvertTo-Json | Set-Content "$K\wordfinder.json" -Encoding ASCII
$arg = '/c ""' + $py + '" "' + "$K\wordfinder.py" + '" >> "' + "$K\wordfinder.log" + '" 2>&1"'
$act = New-ScheduledTaskAction -Execute "cmd.exe" -Argument $arg -WorkingDirectory $K
$trg = New-ScheduledTaskTrigger -AtStartup
$prn = New-ScheduledTaskPrincipal -UserId "SYSTEM" -RunLevel Highest
$set = New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName "Karaoke word finder" -Action $act -Trigger $trg -Principal $prn -Settings $set -Force | Out-Null
Stop-ScheduledTask -TaskName "Karaoke word finder" -ErrorAction SilentlyContinue
Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -like "*wordfinder.py*" } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
Start-ScheduledTask -TaskName "Karaoke word finder"
Write-Host "apply: Spotify words engine (hears the TV through the U-Phono)"
# This engine is the TICKER's (it puts Spotify's words on the ticker's LEDs): ticker.py and pictures.py live in
# github.com/callis11/bar-ticker. They are fetched only on a PC where the engine is turned on (engine\on.txt, see
# below): since PC version 186 nothing else on a karaoke PC comes from the ticker's project, and a travelling
# player never has this.
$E = "$K\engine"
New-Item -ItemType Directory -Force $E | Out-Null
icacls "$E" /grant "*S-1-5-32-545:(OI)(CI)M" /T /Q | Out-Null           # the engine (runs as you) saves what it learns here
if ((Test-Path "$E\on.txt") -and -not $travel) {
  foreach ($f in @("ticker.py", "pictures.py")) {
    Get-File "https://raw.githubusercontent.com/callis11/bar-ticker/main/$($f)?t=$(Get-Date -Format yyyyMMddHHmm)" "$E\$f" } }
$launcher = @"
import sys, runpy
log = open(r'$E\engine.log', 'a', buffering=1, encoding='utf-8', errors='replace')
sys.stdout = sys.stderr = log
sys.argv = ['ticker.py', '--engine', '--ffmpeg', r'$($ff.FullName)']
runpy.run_path(r'$E\ticker.py', run_name='__main__')
"@
Set-Content "$E\engine_start.py" $launcher -Encoding ASCII
$pyw = "C:\Program Files\Python312\pythonw.exe"
$user = (Get-ItemProperty "HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon" -ErrorAction SilentlyContinue).DefaultUserName
if (-not $user) { $user = "karaoke" }
if ($user -notlike "*\*") { $user = "$env:COMPUTERNAME\$user" }       # as SYSTEM, Windows needs PC\name for a person's task
$eact = New-ScheduledTaskAction -Execute $pyw -Argument "`"$E\engine_start.py`"" -WorkingDirectory $E
$etrg = New-ScheduledTaskTrigger -AtLogOn -User $user
$eprn = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Limited
Get-CimInstance Win32_Process -Filter "Name='pythonw.exe'" | Where-Object { $_.CommandLine -like "*engine_start.py*" } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
# Dec 14: this engine is OFF unless the file engine\on.txt exists. Nothing is plugged into this PC for it to hear, and
# Andrew uses the PC for karaoke only. (It also flashed a window on the TV every 10 seconds while it looked for its
# line-in box.) The ticker does Spotify words by itself when this engine doesn't answer. To turn it back on: make an
# empty file C:\ProgramData\karaoke\engine\on.txt and press Update Karaoke.
if (Test-Path "$E\on.txt") {
  Register-ScheduledTask -TaskName "Karaoke Spotify words" -Action $eact -Trigger $etrg -Principal $eprn -Settings $set -Force | Out-Null
  Start-ScheduledTask -TaskName "Karaoke Spotify words"
} else {
  Unregister-ScheduledTask -TaskName "Karaoke Spotify words" -Confirm:$false -ErrorAction SilentlyContinue
  Write-Host "  off: nothing is plugged in for it to hear (to turn it on, make the file $E\on.txt and press Update Karaoke)"
}
Write-Host "apply: Bar Karaoke player (our own; replaces PiKaraoke)"
$BIN = "$K\bin"
New-Item -ItemType Directory -Force $BIN | Out-Null
# who's next is kept across the update (Dec 25, 2026): the line is read from the running player and written to
# line.json; the new player reads it when it starts (barkaoke.py line_restore). The open mic's own songs aren't kept.
try {
  $ln = Invoke-RestMethod "http://127.0.0.1:5555/api/state" -TimeoutSec 4
  $lnAll = @()
  if ($ln.now -and -not $ln.now.open_mic) { $lnAll += $ln.now }
  if ($ln.queue) { $lnAll += @($ln.queue) }
  $lnKeep = @($lnAll | Where-Object { $_.yt -and -not $_.open_mic } | ForEach-Object {
    @{ who = "$($_.who)"; yt = "$($_.yt)"; title = "$($_.title)"; kind = "$($_.kind)"; channel = "$($_.channel)"; dur = [int]([double]"0$($_.dur)") } })
  if ($lnKeep.Count -gt 0) {
    $lnJson = @{ at = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds(); items = $lnKeep } | ConvertTo-Json -Depth 5
    New-Item -ItemType Directory -Force "$K\player" | Out-Null
    Set-Content "$K\player\line.json" $lnJson -Encoding UTF8   # in the player's folder (it may change files there)
    Write-Host "apply: who's next is kept ($($lnKeep.Count) song(s)); the line comes back when the player restarts"
  }
} catch { Write-Host "apply: couldn't read who's next (the line starts empty): $($_.Exception.Message)" }
Remove-Item "$K\line.json" -Force -ErrorAction SilentlyContinue   # (version 174 kept it here, where the player couldn't replace it)
# stop the player and any song downloads first, so their files can be replaced (they start again at the end)
Get-CimInstance Win32_Process -Filter "Name='pythonw.exe'" | Where-Object { $_.CommandLine -like "*player_start.py*" } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
Get-Process yt-dlp, ffmpeg -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "$K*" } | Stop-Process -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 2
if (-not (Test-Path "$BIN\yt-dlp.exe")) {   # after the first install it updates itself (weekly task)
  Get-File "https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp.exe" "$BIN\yt-dlp.exe" }
if (-not (Test-Path "$BIN\deno.exe")) {                                  # yt-dlp needs it to read YouTube
  Get-File "https://github.com/denoland/deno/releases/latest/download/deno-x86_64-pc-windows-msvc.zip" "$K\deno.zip"
  Expand-Archive "$K\deno.zip" -DestinationPath $BIN -Force
}
$P = "$K\player"
New-Item -ItemType Directory -Force $P | Out-Null
icacls "$P" /grant "*S-1-5-32-545:(OI)(CI)M" /T /Q | Out-Null
foreach ($f in @("barkaoke.py", "tv.html", "remote.html")) {
  Get-File "https://raw.githubusercontent.com/callis11/barkaoke/$REF/karaoke-pc/$($f)?t=$(Get-Date -Format yyyyMMddHHmm)" "$P\$f" }
try { (Invoke-RestMethod "https://raw.githubusercontent.com/callis11/barkaoke/$REF/karaoke-pc/pc-version.txt?t=$(Get-Date -Format yyyyMMddHHmm)" -UseBasicParsing -TimeoutSec 20).ToString().Trim() |
  Set-Content "$P\version.txt" -Encoding ASCII } catch {}   # shown small in the TV's corner
@{ ffmpeg = "$($ff.FullName)"; ytdlp = "$BIN\yt-dlp.exe" } | ConvertTo-Json | Set-Content "$P\barkaoke.json" -Encoding ASCII
$plaunch = @"
import sys, runpy
log = open(r'$P\player.log', 'a', buffering=1, encoding='utf-8', errors='replace')
sys.stdout = sys.stderr = log
sys.argv = ['barkaoke.py']
runpy.run_path(r'$P\barkaoke.py', run_name='__main__')
"@
Set-Content "$P\player_start.py" $plaunch -Encoding ASCII
$pact = New-ScheduledTaskAction -Execute $pyw -Argument "`"$P\player_start.py`"" -WorkingDirectory $P
Register-ScheduledTask -TaskName "Bar Karaoke player" -Action $pact -Trigger (New-ScheduledTaskTrigger -AtLogOn -User $user) -Principal $eprn -Settings $set -Force | Out-Null
# retire PiKaraoke: it no longer starts by itself (still installed; nothing else changes)
$startup = "C:\Users\$($user.Split('\')[-1])\AppData\Roaming\Microsoft\Windows\Start Menu\Programs\Startup"
Get-ChildItem $startup -Filter "*PiKaraoke*" -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue
Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like "*pikaraoke*" -and $_.CommandLine -notlike "*barkaoke*" } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
Unregister-ScheduledTask -TaskName "PiKaraoke weekly update" -Confirm:$false -ErrorAction SilentlyContinue
$yact = New-ScheduledTaskAction -Execute "$BIN\yt-dlp.exe" -Argument "-U"
Register-ScheduledTask -TaskName "yt-dlp weekly update" -Action $yact -Trigger (New-ScheduledTaskTrigger -Weekly -DaysOfWeek Sunday -At 5am) -Principal (New-ScheduledTaskPrincipal -UserId "SYSTEM" -RunLevel Highest) -Force | Out-Null
Get-CimInstance Win32_Process -Filter "Name='pythonw.exe'" | Where-Object { $_.CommandLine -like "*player_start.py*" } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
Get-CimInstance Win32_Process -Filter "Name='msedge.exe'" | Where-Object { $_.CommandLine -like "*localhost:5555/tv*" } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
Start-ScheduledTask -TaskName "Bar Karaoke player"
Write-Host "apply: this PC's own phone app (karaoke-pc/app in this repository; nothing of it comes from the ticker's project)"
# The app (app.py), the phone page, the guests' page and their icons are this repository's own since PC version 186.
# Until then they were the ticker's program run as a "stand-in" (ticker.py --standin) and the ticker's pages, fetched
# from callis11/bar-ticker. The folder keeps its old name: the Top 10, the admin PIN and the music choice live in it.
# The ticker's old files stay where they are (nothing is deleted on the PC); the player runs app.py, and only if
# that can't start twice in a row does it fall back to the old copy until its next restart.
$SI = "$K\standin"
New-Item -ItemType Directory -Force $SI | Out-Null
icacls "$SI" /grant "*S-1-5-32-545:(OI)(CI)M" /T /Q | Out-Null
foreach ($f in @("app.py", "index.html", "play.html", "ipad.html", "ipad-play.html", "ipad-manifest.json", "ipad-play-manifest.json", "manifest.json", "play-manifest.json", "trivia.json",
                 "icon-32.png", "icon-180.png", "icon-192.png", "icon-512.png", "play-32.png", "play-180.png", "play-192.png", "play-512.png")) {
  Get-File "https://raw.githubusercontent.com/callis11/barkaoke/$REF/karaoke-pc/app/$($f)?t=$(Get-Date -Format yyyyMMddHHmm)" "$SI\$f" }
Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like "*--standin*" -or $_.CommandLine -like "*standin\app.py*" } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
# (the firewall rules for the front door, 80, and these pages, 8080, are made with the others at the top)
Write-Host "apply: Update Karaoke button on the desktop"
Get-File "https://raw.githubusercontent.com/callis11/barkaoke/$REF/karaoke-pc/update-now.ps1?t=$(Get-Date -Format yyyyMMddHHmm)" "$K\update-now.ps1"
try {
  $lnk = "C:\Users\Public\Desktop\Update Karaoke.lnk"
  $sh = New-Object -ComObject WScript.Shell
  $sc = $sh.CreateShortcut($lnk)
  $sc.TargetPath = "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe"
  $sc.Arguments = "-NoProfile -ExecutionPolicy Bypass -File `"$K\update-now.ps1`""
  $sc.WorkingDirectory = $K
  $sc.IconLocation = "$env:SystemRoot\System32\shell32.dll,238"
  $sc.Description = "Get the newest karaoke software now and show the version"
  $sc.Save()
  $b = [IO.File]::ReadAllBytes($lnk); $b[0x15] = $b[0x15] -bor 0x20; [IO.File]::WriteAllBytes($lnk, $b)   # "Run as administrator"
} catch { Write-Host "  couldn't make the desktop button: $($_.Exception.Message)" }
Write-Host "apply: ok (player: http://localhost:5555/tv, word finder: http://localhost:5556/status, Spotify words: http://localhost:5557/engine/state)"
