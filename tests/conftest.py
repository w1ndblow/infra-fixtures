import logging
import sys

from src.os import change_dir

ch = logging.StreamHandler(sys.stdout)
ch.setFormatter(
    logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
)
logging.getLogger().addHandler(ch)
logging.getLogger().setLevel(logging.INFO)
logging.getLogger("Integration").setLevel(logging.DEBUG)
logging.getLogger("Manager").setLevel(logging.DEBUG)
logging.getLogger("Config").setLevel(logging.DEBUG)
logging.getLogger("Reporter").setLevel(logging.DEBUG)
logger = logging.getLogger("Tests")


def pytest_configure(config):
    config.addinivalue_line(
        "markers",
        "network: mark tests as tests witch need internet (run with '-m network').",
    )

    config.addinivalue_line(
        "markers", "slow: mark tests as slow (deselect with '-m \"not slow\"')."
    )
