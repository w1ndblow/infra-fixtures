import socket

import pytest
import requests

from src.infratest import AnsibleVars


def test_consul_port(host):
    assert (
        host.socket("tcp://0.0.0.0:8301").is_listening
        or host.socket("tcp://:::8301").is_listening
    )


@pytest.mark.usefixtures("AnsibleVars")
def test_consul_leader_elected(host, AnsibleVars):
    servers = []
    response = requests.get(
        "http://{}:8500/v1/status/leader".format(host.run("hostname").stdout)
    )
    for mach in AnsibleVars["groups"]["consul-server"]:
        servers.append(socket.gethostbyname(mach))
    assert response.json().split(":")[0] in servers


@pytest.mark.usefixtures("AnsibleVars")
def test_consul_peers_registered(host, AnsibleVars):
    response = requests.get(
        "http://" + host.run("hostname").stdout + ":8500/v1/status/peers"
    )
    count_of_hosts_in_inventory = len(AnsibleVars["groups"]["consul-server"])
    count_of_response = len(response.json())
    assert count_of_hosts_in_inventory == count_of_response
