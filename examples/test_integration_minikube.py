"""Example integration test suite: base metacontroller package installation
in minikube and its health checks.

There is nothing specific to a particular application here — only
metacontroller itself is verified:

    - the metacontroller pod is Running and the StatefulSet is ready
    - the CRDs (compositecontrollers, controllerrevisions) are registered
      and in the Established state
    - the metacontroller.k8s.io API group responds to requests
    - the StatefulSet uses the official metacontroller image
    - the metacontroller ServiceAccount is created

Generic infrastructure (minikube profile, kubectl wrappers, waiting for
pods, port-forward) lives in src/minikube.py; the metacontroller
installation (helm/kustomize) — in the metacontroller fixture below.

Environment requirements:
    - docker, kubectl, minikube
    - pytest

Run:
    cd /home/windblow/Projects/infra-fixtures
    pytest examples/test_integration_minikube.py -s
"""
from __future__ import annotations

import json

import pytest

from src.minikube import (
    run,
    wait_pod_ready,
)
from src.minikube import cluster, kubectl, kubectl_context  # noqa: F401  (fixtures re-exported for pytest)

API_GROUP = "metacontroller.k8s.io"
API_VERSION = "v1"
# CRDs installed by the base metacontroller package.
BASE_CRDS = ("compositecontrollers", "controllerrevisions")
METACONTROLLER_NS = "metacontroller"
# Metacontroller installation source for the example suite. The helm chart
# on GitHub Pages is no longer available (404), so the official production
# kustomize catalog is the default. If you have your own helm chart, set it
# via METACONTROLLER_CHART.
METACONTROLLER_CHART = os.environ.get("METACONTROLLER_CHART")
METACONTROLLER_KUSTOMIZE = os.environ.get(
    "METACONTROLLER_KUSTOMIZE",
    "https://github.com/metacontroller/metacontroller.git//manifests/production",
)

# --------------------------------------------------------------------------- #
# fixtures
# --------------------------------------------------------------------------- #
@pytest.fixture(scope="module")
def metacontroller(kubectl_context):
    """Installs metacontroller: from a helm chart (if METACONTROLLER_CHART
    is set) or from the official production kustomize catalog (default)."""
    if METACONTROLLER_CHART:
        run(["helm", "repo", "add", "metacontroller",
             "https://metacontroller.github.io/metacontroller-helm"], check=False)
        run(["helm", "repo", "update"])
        run([
            "helm", "upgrade", "--install", "metacontroller",
            METACONTROLLER_CHART,
            "--namespace", METACONTROLLER_NS,
            "--create-namespace",
            "--wait",
            "--timeout", "5m",
        ], timeout=600)
    else:
        # The production catalog includes the namespace, RBAC, CRDs
        # and the StatefulSet itself.
        kubectl("apply", "-k", METACONTROLLER_KUSTOMIZE, timeout=120)

    # metacontroller is deployed as a StatefulSet (which has no Available
    # condition in recent k8s versions), so we wait for the pod directly.
    wait_pod_ready(
        "app.kubernetes.io/name=metacontroller",
        METACONTROLLER_NS,
        timeout=300,
    )
    return METACONTROLLER_NS


# --------------------------------------------------------------------------- #
# tests
# --------------------------------------------------------------------------- #
def test_metacontroller_is_running(metacontroller):
    pods = kubectl("get", "pods", "-n", METACONTROLLER_NS, "-o", "json")
    items = json.loads(pods)["items"]
    assert items, "no metacontroller pods found"
    for pod in items:
        phase = pod["status"]["phase"]
        assert phase == "Running", f"pod {pod['metadata']['name']} not Running: {phase}"

    # Check that the StatefulSet is ready.
    out = kubectl("get", "statefulset", "metacontroller",
                  "-n", METACONTROLLER_NS, "-o", "json")
    ss = json.loads(out)
    assert ss["status"].get("readyReplicas", 0) >= 1, "metacontroller StatefulSet not ready"


def test_metacontroller_crds_established(metacontroller):
    """The base package must install the compositecontrollers and
    controllerrevisions CRDs, and both must be Established."""
    out = kubectl("get", "crd", "-o", "json")
    registered = {item["metadata"]["name"] for item in json.loads(out)["items"]}

    for plural in BASE_CRDS:
        crd_name = f"{plural}.{API_GROUP}"
        assert crd_name in registered, f"CRD {crd_name} not registered"

        crd = json.loads(kubectl("get", "crd", crd_name, "-o", "json"))
        conditions = {
            c["type"]: c["status"]
            for c in crd["status"].get("conditions", [])
        }
        assert conditions.get("Established") == "True", (
            f"CRD {crd_name} not Established: {conditions}"
        )


def test_metacontroller_api_is_discoverable(metacontroller):
    """The metacontroller.k8s.io/v1 API group must respond and list both
    resources; kubectl get against them must not fail."""
    raw = kubectl("get", "--raw", f"/apis/{API_GROUP}/{API_VERSION}")
    resources = {r["name"] for r in json.loads(raw)["resources"]}
    for plural in BASE_CRDS:
        assert plural in resources, (
            f"resource {plural} missing from /apis/{API_GROUP}/{API_VERSION}"
        )

    # An empty list without errors proves the API endpoints really work.
    for plural in BASE_CRDS:
        kubectl("get", plural, "-A")


def test_metacontroller_runs_official_image(metacontroller):
    """The StatefulSet must use the official metacontroller image."""
    out = kubectl("get", "statefulset", "metacontroller",
                  "-n", METACONTROLLER_NS, "-o", "json")
    ss = json.loads(out)
    containers = ss["spec"]["template"]["spec"]["containers"]
    assert containers, "no containers in metacontroller StatefulSet"
    for container in containers:
        assert "metacontroller" in container["image"], (
            f"unexpected image: {container['image']}"
        )


def test_metacontroller_serviceaccount_exists(metacontroller):
    """The base package creates the metacontroller ServiceAccount in its
    namespace."""
    kubectl("get", "serviceaccount", "metacontroller", "-n", METACONTROLLER_NS)
