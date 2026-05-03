import socket
import time


import kubernetes.client
from kubernetes.stream import portforward


def get_unused_port():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(("", 0))
    addr = s.getsockname()
    port = addr[1]
    s.close()

    return port


class PortForward:
    def __init__(
        self,
        client: kubernetes.clinet,
        namespace: str,
        pod_name: str,
        pod_port: int,
        wait_timeout: float = 30.0,
        max_retries: int = 3,
    ):
        self.wait_timeout = wait_timeout
        self.max_retries = max_retries
        self.listen_host = "127.0.0.1"
        self.namespace = namespace
        self.pod_name = pod_name
        self.pod_port = pod_port
        self.client = client

    def __enter__(self):
        for retry in range(self.max_retries):
            try:
                self.listen_port = get_unused_port()
                port_mapping = f"{self.listen_port}:{self.pod_port}"
                print(f"Attempt {retry + 1}")
                print(
                    "Try to port-forward port {} of pod {}/{} to {}:{}".format(
                        self.pod_port,
                        self.namespace,
                        self.pod_name,
                        self.listen_host,
                        self.listen_port,
                    )
                )
                with portforward(
                    self.k8sclient.connect_get_namespaced_pod_portforward,
                    self.pod_name,
                    self.namespace,
                    ports=f"{self.pod_port}:{self.listen_port}",
                ):
                    self._wait_for_port()
                    return self
            except Exception as e:
                print(f"Error occured on setting up port-forward: {e}")
                print("Ignore error. Retrying")
                pass
            finally:


        raise Exception(
            "Error on setting up port-forward. Max retries count is reached"
        )

    def __exit__(self, type, value, traceback):
        self.proc.terminate()

    def _wait_for_port(self):
        """Wait until a port starts accepting TCP connections.
        Raises:
            TimeoutError: The port isn't accepting connection after time specified in `timeout`.
        """
        start_time = time.perf_counter()
        host = self.listen_host
        port = self.listen_port
        timeout = self.wait_timeout
        while True:
            try:
                with socket.create_connection((host, port), timeout=timeout):
                    break
            except OSError as ex:
                time.sleep(0.01)
                if time.perf_counter() - start_time >= timeout:
                    raise TimeoutError(
                        "Waited too long for the port {} on host {} to start accepting "
                        "connections.".format(port, host)
                    ) from ex
