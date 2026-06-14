"""
Path bootstrap
====================================================================
When Locust loads ``-f locustfiles/<scenario>.py`` it puts the *file's*
directory on ``sys.path`` — not the project root. That breaks
``import config`` / ``import utils``. Importing this module first fixes
the path so the scenario files can use absolute project imports.

Every scenario file starts with::

    import locustfiles.common.bootstrap  # noqa: F401

...but since that import itself needs the root on the path, each file
does the two-line ``sys.path`` insert *before* importing anything from
the project. This module documents the why and is imported for clarity.
"""

import os
import sys

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)
