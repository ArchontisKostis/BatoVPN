# shellcheck shell=bash
# load.sh: loads every core library in dependency order.
# Expects BATOVPN_LIB to point at this folder.

for _lib in config json notify killswitch dns tunnel provider servers status migrate; do
  # shellcheck source=/dev/null
  . "$BATOVPN_LIB/$_lib.sh"
done
unset _lib
