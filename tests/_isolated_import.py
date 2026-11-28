"""Load a leaf module from the integration package without running its __init__.py.

A normal `import custom_components.brother_embroidery.models` first executes
custom_components/brother_embroidery/__init__.py, which needs a real Home Assistant
install. models.py and const.py have no Home Assistant dependency at all, so this
registers fake (empty) parent packages in sys.modules first and loads the real file
directly - the only thing bypassed is __init__.py itself; models.py's own
`from .const import ...` still resolves to the real const.py on disk.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
import types

_PKG_NAME = "custom_components.brother_embroidery"
_PKG_PATH = Path(__file__).parent.parent / "custom_components" / "brother_embroidery"


def load_pure_module(name: str):
    """Import `custom_components.brother_embroidery.<name>` without its __init__.py."""
    if "custom_components" not in sys.modules:
        namespace_pkg = types.ModuleType("custom_components")
        namespace_pkg.__path__ = [str(_PKG_PATH.parent)]
        sys.modules["custom_components"] = namespace_pkg

    if _PKG_NAME not in sys.modules:
        fake_pkg = types.ModuleType(_PKG_NAME)
        fake_pkg.__path__ = [str(_PKG_PATH)]
        sys.modules[_PKG_NAME] = fake_pkg

    full_name = f"{_PKG_NAME}.{name}"
    if full_name in sys.modules:
        return sys.modules[full_name]

    spec = importlib.util.spec_from_file_location(full_name, _PKG_PATH / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[full_name] = module
    spec.loader.exec_module(module)
    return module
