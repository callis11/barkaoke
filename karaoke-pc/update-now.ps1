# "Update Karaoke" button (shortcut on the desktop, made by apply.ps1). Checks GitHub for a newer version, installs it
# right away instead of waiting for the 15-minute check, then shows what's running. Needs "Yes" on the Windows prompt.
$Host.UI.RawUI.WindowTitle = "Update Karaoke"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$K = "C:\ProgramData\karaoke"
$base = "https://raw.githubusercontent.com/callis11/barkaoke/main/karaoke-pc"
function Installed { if (Test-Path "$K\version.txt") { (Get-Content "$K\version.txt" -Raw).Trim() } else { "none" } }
function Say($t, $c = "White") { Write-Host $t -ForegroundColor $c }

Say ""
Say "  UPDATE KARAOKE" Cyan
Say ""
$have = Installed
# (read from the exact commit main is at: the plain address can be up to 5 minutes behind a push)
$from = $base
try {
  $sha = "$((Invoke-RestMethod "https://api.github.com/repos/callis11/barkaoke/git/ref/heads/main" -UserAgent "karaoke-pc" -UseBasicParsing -TimeoutSec 20).object.sha)".Trim()
  if ($sha -match '^[0-9a-f]{40}$') { $from = "https://raw.githubusercontent.com/callis11/barkaoke/$sha/karaoke-pc" }
} catch { }
try { $latest = (Invoke-RestMethod "$from/pc-version.txt?t=$(Get-Date -Format yyyyMMddHHmmss)" -UseBasicParsing -TimeoutSec 20).ToString().Trim() }
catch { $latest = "" }
Say "  On this PC : version $have"
if (-not $latest) {
  Say "  Latest     : couldn't reach GitHub (is the internet up?)" Yellow
} else {
  Say "  Latest     : version $latest"
  Say ""
  if ($latest -eq $have) {
    Say "  Already up to date." Green
  } else {
    Say "  Installing version $latest now. This takes 1 to 3 minutes (longer if it has to download something big)." Yellow
    Say "  The TV's karaoke page closes and comes back by itself."
    try { Set-Content "$K\update-now.txt" (Get-Date -Format s) } catch { }   # "now": apply.ps1 doesn't wait for a gap between singers
    try { Start-ScheduledTask -TaskName "Karaoke PC sync" -ErrorAction Stop }
    catch { Say "  Couldn't start the updater: $($_.Exception.Message)" Red }
    $t0 = Get-Date
    while ((Installed) -ne $latest -and ((Get-Date) - $t0).TotalMinutes -lt 20) {
      Write-Host "." -NoNewline
      Start-Sleep -Seconds 5
    }
    Say ""
    if ((Installed) -eq $latest) { Say "  Done: now on version $latest." Green }
    else { Say "  Still not finished after 20 minutes. Last lines of the update log:" Red
           Get-Content "$K\update.log" -Tail 12 -ErrorAction SilentlyContinue | ForEach-Object { Say "    $_" } }
  }
}

Say ""
Say "  What's running:" Cyan
Start-Sleep -Seconds 3
function Ask($url) { try { Invoke-RestMethod $url -TimeoutSec 8 } catch { $null } }
$p = $null
foreach ($i in 1..10) { $p = Ask "http://localhost:5555/api/info"; if ($p) { break }; Start-Sleep -Seconds 3 }
if ($p) {
  Say "    Player      : running, version $($p.version), $($p.songs) songs" Green
  $drv = "$($p.songs_dir)".Substring(0, [Math]::Min(2, "$($p.songs_dir)".Length))
  Say "    Songs kept  : $($p.songs_dir)  ($($p.free_gb) GB free on $drv)"
  if ($null -ne $p.c_free_gb -and $drv -ne "C:") { Say "    C: drive    : $($p.c_free_gb) GB free (Windows and the programs only)" }
  if ($p.songs_move -and $p.songs_move.note) { Say "    Note        : $($p.songs_move.note)" Yellow }
} else {
  # (Karaoke Go, first start after v144: the player moves its songs to the D: drive before it answers)
  $moving = Get-CimInstance Win32_Process -Filter "Name='robocopy.exe'" -ErrorAction SilentlyContinue | Where-Object { $_.CommandLine -like '*karaoke-songs*' }
  if ($moving) { Say "    Player      : moving the songs to the D: drive (one time, 10-20 minutes). It starts by itself after." Yellow }
  else { Say "    Player      : NOT answering (try the button again in a minute, or restart the PC)" Red }
}
$w = $null
foreach ($i in 1..10) { $w = Ask "http://localhost:5556/status?voice=1"; if ($w) { break }; Start-Sleep -Seconds 3 }
if ($w) {
  $v = $w.voice
  $doing = if ($w.busy) { "lining up words for a song" } elseif ($v.running) { "voice timing a song" } else { "idle or reviewing" }
  Say "    Word finder : running ($doing)" Green
  if ($v) { Say "    Voice timing: $($v.done) songs done, $($v.left) to go" }
} else { Say "    Word finder : NOT answering" Red }
Say ""
Say "  Press any key to close."
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
