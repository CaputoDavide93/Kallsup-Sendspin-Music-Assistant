#!/bin/sh
# Refuse to flash while firmware/secrets.yaml still holds the example values.
# Usage: tools/check-secrets.sh [path to secrets.yaml]
# Exit 0: the four secrets are set. Exit 1: one is missing or still the example value.
# It prints the names of the keys, never their values.
file="${1:-firmware/secrets.yaml}"

if [ ! -f "$file" ]; then
  echo "refusing: $file does not exist. Copy firmware/secrets.yaml.example to it and fill it in." >&2
  exit 1
fi

bad=0
for key in wifi_ssid wifi_password fallback_password api_encryption_key; do
  # The value after "key:", without a trailing comment or surrounding quotes.
  value=$(sed -n "s/^$key:[[:space:]]*//p" "$file" | head -n 1 \
    | sed -e 's/[[:space:]]*#.*$//' -e 's/^"\(.*\)"$/\1/' -e "s/^'\(.*\)'\$/\1/")
  case "$value" in
    "")
      echo "refusing: $key is missing or empty in $file" >&2
      bad=1 ;;
    CHANGE_ME | CHANGE_ME_KEY)
      echo "refusing: $key in $file is still the example value (CHANGE_ME). Set a real one." >&2
      bad=1 ;;
  esac
done
[ "$bad" -eq 0 ] || exit 1
echo "secrets ok: no example values left in $file"
