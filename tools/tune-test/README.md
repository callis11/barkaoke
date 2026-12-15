# Sound tune tests (PC version 124, Dec 14 2026)

The sound tune is the karaoke PC's equalizer: `tv.html` ("the sound tune") runs each song's sound through a low
cut, bass, voice and treble; `barkaoke.py` ("the sound tune") keeps the settings and hands them out on `/api/audio`
(`eq`). These are the tests it was built with. Nothing on the PC or the ticker uses this folder.

## The rig
A real player on made-up files, and a real Chrome (`/usr/bin/google-chrome`, `pip install playwright`):

    mkdir -p /tmp/tune/pc /tmp/tune/songs/karaoke
    cp karaoke-pc/barkaoke.py karaoke-pc/tv.html /tmp/tune/pc/
    printf '{"port": 5611, "songs": "/tmp/tune/songs", "open_tv": false, "open_mic": false, "intro_secs": 1, "words_wait": 1, "fix_first": false, "standin": false, "front_port": 5612}' > /tmp/tune/pc/barkaoke.json
    ffmpeg -f lavfi -i "testsrc=size=320x180:rate=15:duration=40" -f lavfi \
      -i "aevalsrc='0.2*sin(2*PI*50*t)+0.2*sin(2*PI*150*t)+0.2*sin(2*PI*1000*t)+0.2*sin(2*PI*8000*t)':s=48000:d=40" \
      -c:v libx264 -pix_fmt yuv420p -c:a aac -b:a 256k -shortest "/tmp/tune/songs/karaoke/Test Tones (Karaoke Version)---tunetest001.mp4"
    cd /tmp/tune/pc && python3 barkaoke.py

The song is four steady tones (50, 150, 1000, 8000 Hz), so what the filters do to each can be read straight off.

## The tests
- `test_tv.py`: opens `/tv` the way the PC does (`--autoplay-policy=no-user-gesture-required`), puts the song in
  line, and measures each tone before and after the filters with the browser's own analyser; also asks the browser
  what its filters do at 15 pitches (its maths, not ours). Then: settings changed mid-song, everything at 0 (must be
  an exact pass-through), switched off mid-song (straight through at once), back on, the video keeping time, and off
  + song over (the page starts fresh, plain sound). `python3 test_tv.py noflag` is a browser that isn't allowed to
  start sound by itself: the page must leave the video's own sound alone until the sound engine really runs.
- `test_app.py`: the phone app's card at phone size, against a ticker in the sim that points at the rig
  (`python3 ticker.py --sim --demo --port 8099` in a copy of bar-ticker with `pikaraoke.json` =
  `{"url": "http://127.0.0.1:5611"}`): taps every button and checks what the PC ends up with.
- `peaks.py` (numpy, scipy): why the tune turns everything down 3 dB while the low cut is on. Taking the bottom out
  of a song mastered right up to full level can push its peaks OVER full level (about 0 to 3 dB on normal songs,
  5 to 6 on a made-up worst case), and a peak over full level is a new crackle.

## What they showed (Dec 14)
| | 50 Hz | 150 Hz | 1 kHz | 8 kHz |
|---|---|---|---|---|
| the bar tune (cut 80, bass -3) | -22.4 dB | -5.3 | -3.0 | -3.0 |
| cut 120, bass +4, treble -6 | -33.4 | -4.6 | -7.0 | -11.7 |
| on, everything at 0 | 0.0 | 0.0 | 0.0 | 0.0 |

The -3.0 on everything in the first row is the turn-down. No peak in the response (smooth 24 dB an octave below
80 Hz). 3.00 s of song played in 3.00 s. Not tested: Windows, Edge, the real PC, real music by ear.
