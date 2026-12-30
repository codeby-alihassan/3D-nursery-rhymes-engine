#!/bin/bash
# usage: prev.sh w h spp name...
S=/tmp/claude-0/s/374074741004/scratchpad; W=$1;H=$2;Q=$3; shift 3
for w in "$@"; do (timeout 170 $S/vb/bin/python /home/user/beepbeep/scripts/lineup.py $w $S/prev/$w.png $W $H $Q 2 2>&1 | grep -vE "Deprec|use_nodes|^Fra|Saved|^$|CUEW" | tail -12) & done; wait
