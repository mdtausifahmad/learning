# Source from the repository root for optional read-only inspection.
COURSE_ROOT="$PWD"
COURSE_STAFF="$COURSE_ROOT/labs/45-52-staff"
k() {
  kubectl --kubeconfig "$COURSE_ROOT/labs/07-local-cluster/.state/kubeconfig" \
    --context kind-k8s-visual-lab "$@"
}
