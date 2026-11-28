# Source from the repository root. Every API request has an explicit local target.
COURSE_ROOT="$PWD"
COURSE_LAB="$COURSE_ROOT/labs/13-19-connectivity"
k() {
  kubectl --kubeconfig "$COURSE_ROOT/labs/07-local-cluster/.state/kubeconfig" \
    --context kind-k8s-visual-lab "$@"
}

# Call after rollout status. Ignore an older Pod that is still terminating.
course_ready_pod() {
  k -n connectivity-lab get pods -l "app=$1" -o json | python3 -c '
import json, sys
pods = json.load(sys.stdin)["items"]
print(next(p["metadata"]["name"] for p in pods
    if not p["metadata"].get("deletionTimestamp")
    and any(c["type"] == "Ready" and c["status"] == "True"
            for c in p["status"].get("conditions", []))))
'
}
