import os
import platform
import subprocess

import pytest


def ping_host(hostname: str, count=1) -> bool:
    param = "-n" if platform.system().lower() == "windows" else "-c"
    command = ["ping", param, str(count), hostname]
    try:
        output = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        return output.returncode == 0
    except Exception:
        return False


@pytest.fixture
def set_environ(request):
    for k, v in request.param.items():
        os.environ[k] = v
    yield
    for k in request.param.keys():
        del os.environ[k]


@pytest.fixture
def change_dir(request, tmp_path):
    cur_dir = os.getcwd()
    if hasattr("request", "param"):
        os.chdir(f"{cur_dir}/{request.param[0]}")
    else:
        os.chdir(tmp_path)
    yield
    os.chdir(cur_dir)
