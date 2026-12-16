# Efficiency Suggestions & Improvements for Karaoke PC + Ticker Controls

**Date:** December 16, 2026  
**From:** Full code + HANDOFF review (physical hardware not tested from this session)  
**Purpose:** Suggestions only, with reasons. For Claude and Andrew to review before any implementation. Focus on dual computer setups (home main karaoke PC + Pi ticker vs portable Karaoke Go travel PC).

See also the matching file in `callis11/bar-ticker` for the ticker-side view. These two documents together cover the shared system.

## Current State Summary

- **barkaoke**: Karaoke system for main home PC and Karaoke Go (travelling Atom mini PC). Large `barkaoke.py`. Travelling player via Tailscale + `travel.json`. Stand-in mode serves phone pages when no ticker. Recent features: Wi-Fi network join card (travel), corner game stream + PC remote on admin page, HDMI/3.5mm sound switch, equalizer, iPad ES2019 copies. Version ~151. Updates via `sync.ps1` every 15 min.
- **Shared with bar-ticker**: Phone control pages (`index.html`, `play.html`) downloaded from the ticker repo. Ticker itself is the home LED bar display.
- **Two setups / purposes**:
  1. **Home**: Main karaoke PC + Pi ticker fully integrated. Full features.
  2. **Travel**: Karaoke Go standalone or linked. Lighter, portable, different Wi-Fi/sound constraints. Must work independently.

Functionality looks complete and well-tested in simulation per HANDOFF; several items still await real-hardware confirmation (especially travel Wi-Fi, corner stream on Atom, sound paths). Focus here is efficiency across the different computers and purposes.

## Key Suggestions (why) — prioritized for dual setups

1. **Own or better-sync the phone pages**  
   Move primary control of the app pages into this repo (or a clear bidirectional sync) so Karaoke Go can run fully independently.  
   **Why:** Travel purpose requires no dependency on the home ticker repo. Reduces coupling and update lag between the two different computer setups.

2. **Explicit mode detection + resource-aware defaults**  
   Detect traveller / Karaoke Go / stand-in / home and apply lighter defaults (smaller corner, fewer concurrent streams, skip heavy tools). Profile the Atom for corner + playback.  
   **Why:** Atom x5 + 4 GB is far more constrained than the main PC. Travel use prioritizes reliability over full features. Prevents stutter and improves "just works" on the portable setup.

3. **Optional PIN / Tailscale restriction for open endpoints**  
   For `/api/corner`, remote, input, Wi-Fi join, etc.  
   **Why:** Travel at a friend's house is an untrusted network; home is trusted. Noted as open risk in HANDOFF. Configurable so home behavior stays the same.

4. **Sound/output profiles per setup**  
   Saved equalizer and output routing presets for main bar wiring vs travel kit.  
   **Why:** Hardware and purpose differ (permanent speakers vs portable). Builds on existing switch and tune work; reduces setup friction when moving the PC.

5. **Update strategy tuned to purpose**  
   Longer or on-demand intervals when travelling; clear status.  
   **Why:** Home can pull frequently; travel may be on limited or metered Wi-Fi. Efficiency for the portable computer.

6. **Expand travel and dual-mode tests**  
   More coverage in `tools/travel-test` and related for Wi-Fi, corner, page serving, resource limits.  
   **Why:** Dual setups have many edge cases. Better sim coverage + clear "tested on real" notes improve confidence.

7. **Documentation split**  
   Keep HANDOFF as append-only history; add short STATUS.md for current dual-setup state and open items.  
   **Why:** Large HANDOFF slows new-chat reviews. Concise status helps Claude and Andrew focus on efficiency improvements.

## Streamlining Code Usage, Guest App Ease, and Supporting the Weaker PC (added Dec 16)

### Streamline code and how it is used
- Break large `barkaoke.py` into focused pieces (player core, travel/remote, words proxy, audio/equalizer, Wi-Fi). Use clear mode flags so home full paths and travel light paths are obvious.
- Keep apply.ps1 / sync.ps1 simple: small PCs skip heavy installs automatically (already partially done).
- **Why:** Makes it easier to change travel behavior without risking the main home PC, and vice versa. Clearer for reviews and future work on either setup.

### Ease of app use for guests
- Guest page (play.html) stays minimal: search, name, queue, trivia join. Auto simple mode on Karaoke Go with larger buttons and plain status messages (copying, ready, link slow).
- Friendly fallbacks when the weaker PC or Tailscale link is the bottleneck.
- **Why:** Guests should not care which computer is running. Simple flow works the same at home or at a friend's house and reduces confusion when the travel PC is in use.

### Helping the weaker Karaoke Go PC without affecting the strong home setup
- Detect small/travel PC and automatically:
  - Default corner stream to Small / top-left, with easy "turn off if it stutters" note.
  - Keep voice-timing and heavy analysis off.
  - Prefer local cached songs + saved words; show clear progress; fall back to direct YouTube karaoke when home is slow or unreachable.
  - Limit concurrent video (karaoke + game corner).
- Home main PC continues full analysis, full features, and ticker integration. Light paths are gated by detection so they never force reduced behavior on the strong machine.
- Surface a simple resource status on the admin page for the travel PC.
- **Why:** Directly addresses the known computing difference (Atom x5 4 GB vs main PC). Makes travel reliable and independent while leaving the home integrated setup completely unchanged. Fallbacks keep the guest experience smooth even when the weaker machine or link is the limit.

## Next Steps

Review with the bar-ticker SUGGESTIONS.md (updated with the same streamlining / guest / weaker-PC section). Prioritize mode flags + guest simple mode + weaker-PC auto-defaults. Implement, test on real Karaoke Go and main PC, then update HANDOFF.md.

Current system appears solid; these are efficiency and dual-purpose improvements only.
