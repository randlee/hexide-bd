"""Load the source tree as its installed package for module tests."""

import importlib
import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if "hexide_bd_tests" not in sys.modules:
    spec = importlib.util.spec_from_file_location(
        "hexide_bd_tests", ROOT / "__init__.py", submodule_search_locations=[str(ROOT)]
    )
    package = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = package
    spec.loader.exec_module(package)


def load(name):
    return importlib.import_module(f"hexide_bd_tests.{name}")
