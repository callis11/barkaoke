# Turns THIS PC into a TRAVELLING karaoke player: it plays songs the karaoke PC at home has prepared, pulled over
# Tailscale, and never analyzes a song itself. Meant for the old mini PC. See TRAVEL.md.
#
# Before this line:
#   - on the karaoke PC at home: Tailscale installed and signed in, and setup-link.ps1 run there;
#   - on this PC: Tailscale installed from https://tailscale.com/download and signed in to the SAME account.
# Then, in PowerShell opened with "Run as administrator":
#   Set-ExecutionPolicy -Scope Process Bypass -Force; irm https://raw.githubusercontent.com/callis11/barkaoke/main/karaoke-pc/setup-travel.ps1 | iex
#
# What it changes on this PC:
#   1. Its Windows name becomes "karaoke-go" (two PCs both called "karaoke" confuse a network). Safe to run right after
#      setup-windows.ps1 in the same window: this rename replaces the "karaoke" one waiting for the restart.
#   2. Tailscale keeps running when nobody is signed in, and this PC is called "karaoke-go" on it.
#   3. C:\ProgramData\karaoke\travel.json is written: the address of the PC at home. That file is what makes the
#      player a travelling player; delete it and restart to turn this back into an ordinary karaoke PC.
#   4. The update check runs, so the newest player is on it.
# Safe to run again.
$K = "C:\ProgramData\karaoke"
$ts = "C:\Program Files\Tailscale\tailscale.exe"
if (-not (Test-Path $ts)) {
  Write-Host "Tailscale isn't on this PC yet. Install it from https://tailscale.com/download, sign in with the same account as the karaoke PC at home, then run this line again." -ForegroundColor Yellow
  return
}
$homeName = if ($env:KARAOKE_HOME) { $env:KARAOKE_HOME } else { "karaoke-home" }
$goName = if ($env:KARAOKE_GO) { $env:KARAOKE_GO } else { "karaoke-go" }
$renamed = $false
if ($env:COMPUTERNAME -ine $goName) {          # any other name (a new PC, or "karaoke" from setup-windows) becomes karaoke-go; also overrides a rename still waiting for a restart
  try { Rename-Computer -NewName $goName -Force -ErrorAction Stop | Out-Null; $renamed = $true; Write-Host "this PC will be called '$goName' after a restart" } catch { Write-Host "couldn't rename this PC: $($_.Exception.Message)" -ForegroundColor Yellow }
}
$tsArgs = @("set", "--unattended=true", "--hostname=$goName")
& $ts $tsArgs
if ($LASTEXITCODE -ne 0) { Write-Host "Tailscale didn't take the settings. Is it signed in? Open Tailscale from the Start menu, sign in, and run this line again." -ForegroundColor Yellow; return }
$homeIp = "$(& $ts ip -4 $homeName 2>$null)".Trim()
if ($homeIp -notmatch '^\d+\.\d+\.\d+\.\d+$') {
  Write-Host "Can't find '$homeName' on your Tailscale. On the karaoke PC at home: is Tailscale signed in to the same account, and has setup-link.ps1 been run there? Then run this line again." -ForegroundColor Yellow
  return
}
$homeUrl = "http://${homeIp}:5555"
$ver = ""
try { $ver = "$((Invoke-RestMethod "$homeUrl/api/info" -UseBasicParsing -TimeoutSec 15).version)" } catch { }
if ($ver) { Write-Host "home answers: the karaoke PC at $homeIp is on version $ver" -ForegroundColor Green } else { Write-Host "home is on Tailscale at $homeIp but its player didn't answer. Carrying on; check that setup-link.ps1 was run on the PC at home." -ForegroundColor Yellow }
New-Item -ItemType Directory -Force $K | Out-Null
@{ home = $homeUrl; name = $goName } | ConvertTo-Json | Set-Content "$K\travel.json" -Encoding ASCII
Write-Host "travel.json written: this PC is a travelling player, home is $homeUrl"
try { Start-ScheduledTask -TaskName "Karaoke PC sync" -ErrorAction Stop; Write-Host "update check started (it takes a few minutes; the player restarts by itself)" } catch { Write-Host "the update check isn't set up on this PC: run setup-windows.ps1 first (see README)" -ForegroundColor Yellow }
Write-Host ""
Write-Host "Done. Now restart this PC (the player and the word finder read travel.json when they start):  Restart-Computer" -ForegroundColor Green
if ($renamed) { Write-Host "(its new name, '$goName', also takes hold at the restart)" }
Write-Host "One more thing, on a phone or computer: https://login.tailscale.com/admin/machines -> the three dots next to"
Write-Host "'$goName' -> Disable key expiry. Otherwise the link stops by itself after about six months."
