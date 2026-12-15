# Karaoke PC sync: runs every 15 minutes (task "Karaoke PC sync", made by setup-windows.ps1). When pc-version.txt
# in the karaoke system's home (github.com/callis11/barkaoke) changes, it downloads and runs apply.ps1 once.
# Log: C:\ProgramData\karaoke\update.log (since the move it keeps everything apply.ps1 prints: "*>&1" below; the
# old sync.ps1 kept only errors, so nobody could see what an update had done)
#
# Part 2 is a safety net. Until December 2026 this system lived inside github.com/callis11/bar-ticker, and this
# PC looked there. Part 2 still looks at that old address, and acts only when the number there CHANGES from what
# it was the first time this file ran. So if the home is ever lost (renamed, deleted, made private before this PC
# has a key), a repair can still be sent through the old address. Each part has its own try/catch: a problem in
# one never stops the other.
$dir = "C:\ProgramData\karaoke"
New-Item -ItemType Directory -Force $dir | Out-Null
$log = Join-Path $dir "update.log"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

# ---- 1. the home ----
$base = "https://raw.githubusercontent.com/callis11/barkaoke/main/karaoke-pc"
# Everything is read from the exact commit main is at: the plain address above can hand out a copy that is up to
# 5 minutes old after a push (Dec 15, 2026: a new number arrived with the old player). If GitHub won't say which
# commit that is (offline, asked too often), the plain address is used like before.
$from = $base
try {
  $sha = "$((Invoke-RestMethod "https://api.github.com/repos/callis11/barkaoke/git/ref/heads/main" -UserAgent "karaoke-pc" -UseBasicParsing -TimeoutSec 20).object.sha)".Trim()
  if ($sha -match '^[0-9a-f]{40}$') { $from = "https://raw.githubusercontent.com/callis11/barkaoke/$sha/karaoke-pc" }
} catch { }
try {
  $remote = (Invoke-RestMethod "$from/pc-version.txt?t=$(Get-Date -Format yyyyMMddHHmm)" -UseBasicParsing -TimeoutSec 20).ToString().Trim()
  $vfile  = Join-Path $dir "version.txt"
  $local  = if (Test-Path $vfile) { (Get-Content $vfile -Raw).Trim() } else { "" }
  if ($remote -and $remote -ne $local) {
    $apply = Invoke-RestMethod "$from/apply.ps1?t=$(Get-Date -Format yyyyMMddHHmm)" -UseBasicParsing -TimeoutSec 30
    Add-Content $log "$(Get-Date -Format s) applying version $remote"
    $out = & ([scriptblock]::Create($apply)) *>&1 | Out-String
    Add-Content $log $out
    Set-Content $vfile $remote
    Add-Content $log "$(Get-Date -Format s) done"
  }
} catch {
  Add-Content $log "$(Get-Date -Format s) error: $_"
}

# ---- 2. the safety net: the old address ----
$oldBase = "https://raw.githubusercontent.com/callis11/bar-ticker/main/karaoke-pc"
$oldSeen = ""
try { $oldSeen = (Invoke-RestMethod "$oldBase/pc-version.txt?t=$(Get-Date -Format yyyyMMddHHmm)" -UseBasicParsing -TimeoutSec 20).ToString().Trim() } catch { }
if ($oldSeen -match '^\d+$') {
  try {
    $ofile = Join-Path $dir "version-old-home.txt"
    if (-not (Test-Path $ofile)) {
      Set-Content $ofile $oldSeen
    } elseif ($oldSeen -ne (Get-Content $ofile -Raw).Trim()) {
      $oapply = Invoke-RestMethod "$oldBase/apply.ps1?t=$(Get-Date -Format yyyyMMddHHmm)" -UseBasicParsing -TimeoutSec 30
      Add-Content $log "$(Get-Date -Format s) the OLD address (bar-ticker) now says $oldSeen : running its apply.ps1"
      $oout = & ([scriptblock]::Create($oapply)) *>&1 | Out-String
      Add-Content $log $oout
      Set-Content $ofile $oldSeen
      Add-Content $log "$(Get-Date -Format s) done (old address)"
    }
  } catch {
    Add-Content $log "$(Get-Date -Format s) old address: $_"
  }
}
