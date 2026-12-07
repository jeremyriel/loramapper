#!/usr/bin/env bash
# macOS double-click launcher: opens Terminal, runs start.sh, keeps the window open on error.
cd "$(dirname "$0")"
./start.sh "$@"
status=$?
if [ $status -ne 0 ]; then
  echo
  read -r -p "[LoRaMapper] exited with an error ($status). Press Return to close..." _
fi
exit $status
