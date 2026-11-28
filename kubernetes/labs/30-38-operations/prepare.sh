#!/bin/sh
# Run from the repository root; changes only the operations teaching namespace.
set -eu
. labs/30-38-operations/env.sh
k apply -f "$COURSE_LAB/namespace.yaml"
k -n operations-lab create configmap operations-code \
  --from-file="$COURSE_LAB/app.py" --from-file="$COURSE_LAB/log.py" \
  --dry-run=client -o yaml | k apply -f -
k apply -f "$COURSE_LAB/web-a.yaml" -f "$COURSE_LAB/client.yaml"
k -n operations-lab rollout restart deployment/web
k -n operations-lab rollout status deployment/web --timeout=180s
k -n operations-lab wait --for=condition=Ready pod/client --timeout=120s
