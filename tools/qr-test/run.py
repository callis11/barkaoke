"""Start the real player with its address read from a file, so a test can take the network away and bring it back.

    python run.py <folder with barkaoke.py> <file holding the address, empty = no network>
"""
import os, sys
player, ipfile = sys.argv[1], sys.argv[2]
sys.path.insert(0, player)
import barkaoke


def lan_ip():
    try:
        with open(ipfile) as f:
            return f.read().strip()
    except OSError:
        return ""


barkaoke.lan_ip = lan_ip
barkaoke.main()
