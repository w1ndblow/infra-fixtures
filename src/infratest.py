import os

import pytest
import yaml


@pytest.fixture()
def default_ansible_vars():
    full_path = os.environ.get("CI_PROJECT_DIR", ".")
    with open(f"{full_path}/defaults/main.yml") as f:
        vars = yaml.safe_load(f)
    return vars


@pytest.fixture()
def AnsibleVars(host):
    return host.ansible.get_variables()
