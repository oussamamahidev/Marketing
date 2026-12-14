#!/bin/sh
set -eu
: "${BACKEND_UPSTREAM:?Set a trusted internal backend hostname:port}"
: "${SSE_MAX_STREAM_DURATION_SECONDS:?Supply the actual backend stream duration}"
: "${PROXY_STREAM_TIMEOUT_SECONDS:?Set a proxy timeout greater than that duration}"
# Reject nginx directives, paths, credentials and arbitrary origin injection.
printf '%s' "$BACKEND_UPSTREAM" | grep -Eq '^[A-Za-z0-9][A-Za-z0-9.-]*:[0-9]{1,5}$' || {
  echo 'BACKEND_UPSTREAM must be a trusted hostname:port' >&2; exit 1;
}
port=${BACKEND_UPSTREAM##*:}
[ "$port" -gt 0 ] && [ "$port" -le 65535 ] || exit 1
for duration in "$SSE_MAX_STREAM_DURATION_SECONDS" "$PROXY_STREAM_TIMEOUT_SECONDS"; do
  printf '%s' "$duration" | grep -Eq '^[1-9][0-9]{0,5}$' || {
    echo 'Stream durations must be positive integer seconds' >&2; exit 1;
  }
done
[ "$PROXY_STREAM_TIMEOUT_SECONDS" -gt "$SSE_MAX_STREAM_DURATION_SECONDS" ] || {
  echo 'Proxy stream timeout must exceed the actual backend stream lifetime' >&2; exit 1;
}
envsubst '${BACKEND_UPSTREAM} ${PROXY_STREAM_TIMEOUT_SECONDS}' < /etc/frontend/nginx.conf.template > /tmp/frontend-nginx.conf
nginx -t -c /tmp/frontend-nginx.conf
exec nginx -c /tmp/frontend-nginx.conf -g 'daemon off;'
