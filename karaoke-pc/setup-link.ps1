# Lets a TRAVELLING karaoke player reach this PC (the karaoke PC that stays home) over Tailscale. See TRAVEL.md.
#
# Before this line: install Tailscale on this PC from https://tailscale.com/download and sign in.
# Then, in PowerShell opened with "Run as administrator":
#   Set-ExecutionPolicy -Scope Process Bypass -Force; irm https://raw.githubusercontent.com/callis11/barkaoke/main/karaoke-pc/setup-link.ps1 | iex
#
# What it changes on this PC, and nothing else:
#   1. Tailscale keeps running when nobody is signed in to Windows, and this PC is called "karaoke-home" on it.
#   2. One firewall rule, "Karaoke travel link": the player's port (5555) may be reached from Tailscale addresses
#      (100.64.0.0/10), which only your own signed-in devices have. Nothing is opened on the router.
# Safe to run again.
$ts = "C:\Program Files\Tailscale\tailscale.exe"
if (-not (Test-Path $ts)) {
  Write-Host "Tailscale isn't on this PC yet. Install it from https://tailscale.com/download, sign in, then run this line again." -ForegroundColor Yellow
  return
}
$name = if ($env:KARAOKE_HOME) { $env:KARAOKE_HOME } else { "karaoke-home" }
$tsArgs = @("set", "--unattended=true", "--hostname=$name")
& $ts $tsArgs
if ($LASTEXITCODE -ne 0) { Write-Host "Tailscale didn't take the settings. Is it signed in? Open Tailscale from the Start menu, sign in, and run this line again." -ForegroundColor Yellow; return }
try {
  $old = @(Get-NetFirewallRule -DisplayName "Karaoke travel link" -ErrorAction SilentlyContinue)
  New-NetFirewallRule -DisplayName "Karaoke travel link" -Direction Inbound -Protocol TCP -LocalPort 5555 -Action Allow -Profile Any -RemoteAddress "100.64.0.0/10" -ErrorAction Stop | Out-Null
  foreach ($o in $old) { Remove-NetFirewallRule -Name $o.Name -ErrorAction SilentlyContinue }
  Write-Host "firewall: 'Karaoke travel link' made (port 5555, from your Tailscale devices only)"
} catch { Write-Host "firewall: the rule could not be made: $($_.Exception.Message)" -ForegroundColor Yellow }
$ip = "$(& $ts ip -4 2>$null)".Trim()
Write-Host ""
Write-Host "Done. This PC is '$name' on Tailscale, address $ip" -ForegroundColor Green
Write-Host "One more thing, on a phone or computer: https://login.tailscale.com/admin/machines -> the three dots next to"
Write-Host "'$name' -> Disable key expiry. Otherwise the link stops by itself after about six months."
