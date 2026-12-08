from unittest.mock import MagicMock

import pytest

pytest.importorskip("binaryninja")

from reai_toolkit.features.match_current_function import match_current_function_dialog as dialog_mod


def test_window_title_names_the_function_being_matched():
    dlg = MagicMock(func=0x4036F8)
    function = MagicMock(start=0x4036F4)
    function.name = "md5_process"
    dlg.bv.get_functions_containing.return_value = [function]

    title = dialog_mod.MatchCurrentFunctionDialog._window_title(dlg)

    assert title == "RevEng.AI: Function matching - md5_process (0x4036f4)"
