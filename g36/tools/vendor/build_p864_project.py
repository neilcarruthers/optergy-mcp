"""Shim: the G36 tools use the repo's single copy of the P864 project generator (optergy_mcp/ddc_p864.py)."""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
import optergy_mcp.ddc_p864 as _gen  # noqa: E402

sys.modules[__name__] = _gen
