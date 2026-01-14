import logging
import os

import pytest

from src.os import ping_host

logger = logging.getLogger("Tests")


@pytest.mark.parametrize(
    "domain,result", [("google.com", True), ("ya.ru", True), ("noexists.local", False)]
)
@pytest.mark.network
@pytest.mark.slow
def test_ping_domain(domain, result):
    delay = ping_host(domain, 1)
    assert delay is result


@pytest.mark.usefixtures("change_dir")
def test_fixture_change_to_tmp():
    assert os.getcwd().startswith("/tmp")
