import psycopg2
from kubernetes import client, config

import src.k8s


def test_connect_to_postgres():
    config.load_kube_config()
    v1 = client.CoreV1Api()
    # apply postgres
    with src.k8s.PortForward(
        client=v1,
        namespace="test_namespace",
        pod_name="test-postgresql-0",
        pod_port=5432,
    ) as pf:
        with psycopg2.connect(
            host=pf.listen_host,
            port=pf.listen_port,
            user="test_username",
            password="test_password",
            database="test_db",
        ) as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT COUNT(*) FROM accounts")
                row = cursor.fetchone()
                assert row[0] >= 1
