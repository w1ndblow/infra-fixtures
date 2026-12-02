# infra-fixtures

Reusable pytest fixtures and helpers for infrastructure integration tests.

This repository is a small toolbox: generic test infrastructure lives in
`src/` and is imported by ready-to-run example suites in `examples/`.
The current focus is integration testing in [minikube](https://minikube.sigs.k8s.io/)
(including [metacontroller](https://metacontroller.github.io/metacontroller/)
installation checks), with a few extra helpers for GitLab CI, Kubernetes and
Ansible/testinfra-based hosts.

**Documentation:** [README.ru.md](README.ru.md) — Russian version of this document.

## Project layout

```
infra-fixtures/
├── src/                                # reusable fixtures and helpers
│   ├── minikube.py                     # minikube lifecycle, kubectl wrappers, port-forward
│   ├── k8s.py                          # PortForward class (python-kubernetes API)
│   ├── gitlab.py                       # GitLab CI pipeline linting fixtures and models
│   ├── os.py                           # host utilities: ping, env vars, working dir
│   └── infratest.py                    # testinfra/Ansible fixtures
├── examples/                           # ready-to-run example test suites
│   ├── test_integration_minikube.py    # base metacontroller package tests in minikube
│   ├── test_consul.py                  # Consul cluster checks (testinfra)
│   ├── test_gitlab.py                  # GitLab CI pipeline linting example
│   └── test_postgres_in_k8s.py         # PostgreSQL connectivity via port-forward
└── tests/                              # tests for the library itself
    └── test_os.py                      # unit tests for src/os.py
```

## Requirements

- Python 3.10+
- [pytest](https://docs.pytest.org/)
- Per-example dependencies, installed only if you run that example:

| Example / module            | Extra dependencies                                   |
|-----------------------------|------------------------------------------------------|
| `test_integration_minikube` | `docker`, `kubectl`, `minikube` binaries             |
| `test_consul`               | `pytest-testinfra`, `requests`, `ansible`           |
| `test_gitlab`               | `python-gitlab`, `PyYAML`                           |
| `test_postgres_in_k8s`      | `kubernetes`, `psycopg2-binary`                     |

There is no packaging: run pytest from the repository root, and the `src`
package will be importable as `src.*`.

## Quick start

```bash
cd infra-fixtures

# Base metacontroller installation tests (starts a dedicated minikube profile)
pytest examples/test_integration_minikube.py -s

# Library's own unit tests
pytest tests/
```

The minikube example suite:

1. starts an isolated minikube profile (`metacontroller-it` by default),
2. installs metacontroller from the official production kustomize catalog
   (or a helm chart, see below),
3. verifies that the installation is healthy and then deletes the profile.

### What it verifies

- the metacontroller pod is `Running` and the StatefulSet is ready;
- the `compositecontrollers` and `controllerrevisions` CRDs are registered
  and `Established`;
- the `metacontroller.k8s.io/v1` API group responds and both resources are
  listable;
- the StatefulSet runs the official metacontroller image;
- the `metacontroller` ServiceAccount exists.

## The `src/minikube` module

Fixtures and helpers for tests against an ephemeral minikube cluster.

### Fixtures

| Fixture          | Scope   | Purpose                                                        |
|------------------|---------|----------------------------------------------------------------|
| `cluster`        | module  | Starts/deletes the minikube profile                            |
| `kubectl_context`| module  | Verifies kubectl points to the profile                         |

Helpers: `run()`, `minikube()`, `kubectl()`, `wait_pod_ready()`,
and the `port_forward()` context manager (forwards a ClusterIP service to a
free local port, with an optional readiness probe):

```python
from src.minikube import port_forward

with port_forward("dev-mdb-mq", "webhook-service", probe=my_probe) as url:
    requests.post(f"{url}/finalize", json=payload)
```

### Environment variables

| Variable               | Default                | Purpose                                     |
|------------------------|------------------------|---------------------------------------------|
| `MINIKUBE_PROFILE`     | `metacontroller-it`    | minikube profile name                       |
| `MINIKUBE_DRIVER`      | `docker`               | minikube driver                             |
| `KEEP_CLUSTER`         | unset                  | `1` — keep the profile after the tests      |
| `SKIP_MINIKUBE_START`  | unset                  | `1` — the profile is already running        |
| `METACONTROLLER_CHART` | unset                  | helm chart for metacontroller installation  |
| `METACONTROLLER_KUSTOMIZE` | official production catalog | kustomize source for metacontroller |

> The metacontroller helm chart on GitHub Pages is no longer available (404),
> so the official kustomize catalog is the default installation source.

## Other modules

- **`src/k8s`** — `PortForward` class built on the `kubernetes` client
  streaming API; used by `examples/test_postgres_in_k8s.py` to reach a
  PostgreSQL pod directly.
- **`src/gitlab`** — the `gitlab_ci_pipeline` fixture plus `Pipeline`/`Job`
  models that lint CI YAML through the GitLab API; see
  `examples/test_gitlab.py`.
- **`src/os`** — `ping_host()` helper, `set_environ` and `change_dir` fixtures.
- **`src/infratest`** — `AnsibleVars` / `default_ansible_vars` fixtures for
  testinfra-based suites; see `examples/test_consul.py`.

## pytest markers

Registered in `tests/conftest.py`:

- `network` — tests that need internet access (run with `-m network`);
- `slow` — slow tests (deselect with `-m "not slow"`).

## License

[MIT](LICENSE)
