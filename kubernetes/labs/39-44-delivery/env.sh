# Source from the repository root. Explicit targets avoid ambient-context mistakes.
COURSE_ROOT="$PWD"
COURSE_DELIVERY="$COURSE_ROOT/labs/39-44-delivery"
k() {
  kubectl --kubeconfig "$COURSE_ROOT/labs/07-local-cluster/.state/kubeconfig" \
    --context kind-k8s-visual-lab "$@"
}
h() {
  if test -x "$COURSE_ROOT/.local/bin/helm"; then
    "$COURSE_ROOT/.local/bin/helm" "$@"
  else
    helm "$@"
  fi
}
hc() {
  h --kubeconfig "$COURSE_ROOT/labs/07-local-cluster/.state/kubeconfig" \
    --kube-context kind-k8s-visual-lab "$@"
}
