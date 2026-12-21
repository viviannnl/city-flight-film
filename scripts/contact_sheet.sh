#!/bin/sh
# One picture of the whole film: 24 evenly spaced frames in a 6x4 grid.  contact_sheet.sh <video.mp4> <out.jpg>
N=$(ffprobe -v error -select_streams v:0 -show_entries stream=nb_frames -of csv=p=0 "$1"); STEP=$(( (N + 23) / 24 ))
ffmpeg -y -loglevel error -i "$1" -vf "select='not(mod(n\,$STEP))',scale=480:-1,tile=6x4" -frames:v 1 -q:v 3 "$2" && echo "$2: every ${STEP}th of $N frames"
