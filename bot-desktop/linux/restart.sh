#!/bin/sh
set -eu

APP_PID=${1:?application process ID is required}
while kill -0 "$APP_PID" 2>/dev/null; do
    sleep 0.2
done
exec /usr/bin/noite-eterna
