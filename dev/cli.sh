#!/bin/bash
# dev/cli.sh: run the batovpn command inside the dev container.
#
# Lets the app on your PC drive the real backend:
#   python app/main.py --windowed --cli dev/cli.sh
# or use it straight from a terminal:
#   bash dev/cli.sh status --json

# Git Bash would otherwise rewrite /opt/... into a Windows path.
export MSYS_NO_PATHCONV=1

exec docker exec -i "${BATOVPN_DEV_CONTAINER:-batovpn-dev}" \
  bash /opt/batovpn/backend/bin/batovpn "$@"
