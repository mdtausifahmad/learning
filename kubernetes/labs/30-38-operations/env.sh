# Source from the repository root. Every request names the local target.
COURSE_ROOT="$PWD"
COURSE_LAB="$COURSE_ROOT/labs/30-38-operations"
k() {
  kubectl --kubeconfig "$COURSE_ROOT/labs/07-local-cluster/.state/kubeconfig" \
    --context kind-k8s-visual-lab "$@"
}
course_ops_pod() {
  k -n operations-lab get pods -l "app=$1" -o json | python3 -c '
import json,sys
print(next(p["metadata"]["name"] for p in json.load(sys.stdin)["items"]
 if not p["metadata"].get("deletionTimestamp") and any(c["type"]=="Ready" and c["status"]=="True" for c in p["status"].get("conditions",[]))))
'
}
