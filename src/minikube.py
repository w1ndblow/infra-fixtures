"""Reusable pytest fixtures and helpers for integration tests in minikube.

Generic part: minikube profile lifecycle, wrappers around minikube/kubectl,
waiting for pods to become ready, and port-forward to a service.
See examples/test_integration_minikube.py for a usage example: tests for a
base metacontroller installation.

Environment variables:
    MINIKUBE_PROFILE=...   — minikube profile name (default: metacontroller-it)
    MINIKUBE_DRIVER=docker — minikube driver (default: docker)
    KEEP_CLUSTER=1         — keep the minikube profile after the tests
    SKIP_MINIKUBE_START=1  — the profile is already running, do not restart it
"""
from __future__ import annotations

import os
import socket
import subprocess
import time
from contextlib import contextmanager

import pytest

PROFILE = os.environ.get("MINIKUBE_PROFILE", "metacontroller-it")
DRIVER = os.environ.get("MINIKUBE_DRIVER", "docker")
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

KEEP_CLUSTER = os.environ.get("KEEP_CLUSTER") == "1"
SKIP_START = os.environ.get("SKIP_MINIKUBE_START") == "1"


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def run(cmd: list[str], check: bool = True, timeout: int = 120,
        input: str | None = None) -> subprocess.CompletedProcess:
    """Runs a command, prints its log line, returns the result."""
    print(f"\n$ {' '.join(cmd)}")
    return subprocess.run(
        cmd,
        check=check,
        text=True,
        input=input,
        timeout=timeout,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )


def minikube(*args: str, check: bool = True, timeout: int = 300) -> str:
    cp = run(["minikube", "-p", PROFILE, *args], check=check, timeout=timeout)
    return cp.stdout


def kubectl(*args: str, check: bool = True, timeout: int = 120,
            input: str | None = None) -> str:
    cp = run(["kubectl", *args], check=check, timeout=timeout, input=input)
    return cp.stdout


def wait_pod_ready(selector: str, namespace: str, timeout: int = 300) -> None:
    """Waits for pods matching a label selector to become Ready.

    More reliable than `kubectl wait deployment/statefulset
    --for=condition=Available`, because recent k8s versions have no
    Available condition for StatefulSets.
    """
    deadline = time.time() + timeout
    last_err = ""
    while time.time() < deadline:
        try:
            kubectl(
                "wait", "pod", "-n", namespace, "-l", selector,
                "--for=condition=Ready", "--timeout=10s",
            )
            return
        except subprocess.CalledProcessError as e:
            last_err = e.output or ""
            time.sleep(3)
    pytest.fail(f"timeout waiting for pods ready ({selector} in {namespace})\n{last_err}")


# --------------------------------------------------------------------------- #
# fixtures: cluster lifecycle
# --------------------------------------------------------------------------- #
@pytest.fixture(scope="module")
def cluster():
    """Starts the minikube profile, deletes it at the end (unless KEEP_CLUSTER)."""
    if not SKIP_START:
        # If the profile already exists, recreate it for determinism.
        minikube("delete", check=False, timeout=120)
        minikube("start", f"--driver={DRIVER}", "--cpus=2", "--memory=4g", timeout=600)
    yield PROFILE
    if not KEEP_CLUSTER:
        minikube("delete", check=False, timeout=120)


@pytest.fixture(scope="module")
def kubectl_context(cluster):
    """minikube switches the kubeconfig to the profile by itself."""
    kubectl("cluster-info")
    return PROFILE


# --------------------------------------------------------------------------- #
# port-forward
# --------------------------------------------------------------------------- #
@contextmanager
def port_forward(namespace: str, service: str, service_port: int = 80,
                 probe=None, timeout: float = 30.0):
    """Forwards service/<service> to a free local port and yields a base URL.

    Services are usually ClusterIP without a node port, so we use
    `kubectl port-forward` in a temporary background process that is
    guaranteed to stop when the context manager exits.

    probe — optional callable that takes the base URL and raises OSError
    while the service is not answering yet (by default only a TCP
    connection to the port-forward is checked).
    """
    # Pick a free local port.
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    local_port = sock.getsockname()[1]
    sock.close()

    # DEVNULL, so the pipe does not fill up and the process does not hang.
    proc = subprocess.Popen(
        ["kubectl", "port-forward", "-n", namespace,
         f"service/{service}", f"{local_port}:{service_port}"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        text=True,
    )
    url = f"http://127.0.0.1:{local_port}"
    try:
        # Wait until the port-forward is up.
        deadline = time.time() + timeout
        while time.time() < deadline:
            if proc.poll() is not None:
                pytest.fail(f"port-forward exited with code {proc.returncode}")
            try:
                if probe is None:
                    with socket.create_connection(("127.0.0.1", local_port), timeout=3):
                        pass
                else:
                    probe(url)
                break
            except OSError:
                time.sleep(0.5)
        else:
            pytest.fail(f"port-forward did not come up within {timeout}s")
        yield url
    finally:
        proc.terminate()
        proc.wait(timeout=10)
