# Source from the repository root. The target is always explicit.
COURSE_ROOT="$PWD"
COURSE_LAB="$COURSE_ROOT/labs/20-29-resources"
k() {
  kubectl --kubeconfig "$COURSE_ROOT/labs/07-local-cluster/.state/kubeconfig" \
    --context kind-k8s-visual-lab "$@"
}
course_resource_pod() {
  k -n resources-lab get pods -l "app=$1" -o json | python3 -c '
import json, sys
print(next(p["metadata"]["name"] for p in json.load(sys.stdin)["items"]
    if not p["metadata"].get("deletionTimestamp")
    and any(c["type"] == "Ready" and c["status"] == "True"
            for c in p["status"].get("conditions", []))))
'
}
# Wait up to 120s for a ready, non-terminating Pod whose UID differs from $2.
course_replacement_pod() {
  local app="$1" old_uid="$2" pod uid i
  for i in $(seq 60); do
    if pod="$(course_resource_pod "$app" 2>/dev/null)" &&
      uid="$(k -n resources-lab get pod "$pod" -o jsonpath='{.metadata.uid}')" &&
      [ -n "$uid" ] && [ "$uid" != "$old_uid" ]; then
      echo "$pod"
      return 0
    fi
    sleep 2
  done
  echo "no ready replacement Pod for app=$app" >&2
  return 1
}
