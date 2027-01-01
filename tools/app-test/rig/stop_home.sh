#!/bin/bash
# stops whatever listens on the home PC ports in this rig (player 5655, word finder 5656)
fuser -k 5655/tcp 5656/tcp > /dev/null 2>&1
sleep 1
