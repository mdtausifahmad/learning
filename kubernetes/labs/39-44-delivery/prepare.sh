#!/bin/sh
set -eu
. labs/39-44-delivery/env.sh
k get node k8s-visual-lab-control-plane >/dev/null
k apply -f "$COURSE_DELIVERY/namespace.yaml"
k -n delivery-lab create configmap delivery-code \
  --from-file=app.py="$COURSE_DELIVERY/chart/files/app.py" \
  --dry-run=client -o yaml | k apply -f -
k apply -f "$COURSE_DELIVERY/canary.yaml" -f "$COURSE_DELIVERY/blue-green.yaml" -f "$COURSE_DELIVERY/client.yaml"
for deployment in web-stable web-canary web-blue web-green; do
  k -n delivery-lab rollout restart "deployment/$deployment"
  k -n delivery-lab rollout status "deployment/$deployment" --timeout=120s
done
k -n delivery-lab wait --for=condition=Ready pod/delivery-client --timeout=120s
