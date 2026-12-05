#!/bin/bash
# BatoVPN entry in the Ports menu. Only starts the app; everything else lives
# in /userdata/system/batovpn.
exec python3 /userdata/system/batovpn/app/main.py "$@"
