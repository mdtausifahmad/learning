# Source from the kubernetes repository root. Explicit file/context on every call.
COURSE_ROOT="$PWD"
COURSE_LAB="$COURSE_ROOT/labs/08-12-application"
k() {
  kubectl --kubeconfig "$COURSE_ROOT/labs/07-local-cluster/.state/kubeconfig" \
    --context kind-k8s-visual-lab "$@"
}
