# shellcheck shell=bash
# json.sh: tiny helpers to print JSON from bash without external tools.

# json_str VALUE: VALUE as a quoted JSON string.
json_str() {
  local s=$1
  s=${s//\\/\\\\}
  s=${s//\"/\\\"}
  s=${s//$'\n'/\\n}
  s=${s//$'\r'/}
  s=${s//$'\t'/\\t}
  printf '"%s"' "$s"
}

# json_str_or_null VALUE: null when VALUE is empty.
json_str_or_null() {
  if [ -n "$1" ]; then json_str "$1"; else printf 'null'; fi
}

# json_num_or_null VALUE: the number, or null when VALUE isn't an integer.
json_num_or_null() {
  if [[ $1 =~ ^-?[0-9]+$ ]]; then printf '%s' "$1"; else printf 'null'; fi
}

# json_bool CONDITION_EXIT_CODE: true for 0, false otherwise.
json_bool() {
  if [ "$1" -eq 0 ]; then printf 'true'; else printf 'false'; fi
}
