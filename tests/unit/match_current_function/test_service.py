from unittest.mock import MagicMock

import pytest

pytest.importorskip("binaryninja")

import revengai

from reai_toolkit.features.match_current_function import (
    match_current_function as mcf_mod,
)


def test_match_current_function_lists_analyzed_functions_via_list_analysis_functions(
    mocker,
):
    mocker.patch("time.sleep")
    config = MagicMock()
    config.get_analysis_id.return_value = 42

    old_api = mocker.patch.object(revengai, "AnalysesResultsMetadataApi").return_value
    old_api.get_functions_list.side_effect = AssertionError(
        "match_functions must list analyzed functions via "
        "FunctionsCoreApi.list_analysis_functions, not the retired "
        "AnalysesResultsMetadataApi.get_functions_list"
    )

    entries = [{"function_id": 7, "function_vaddr": 0x1000, "function_name": "foo"}]
    functions_api = mocker.patch.object(revengai, "FunctionsCoreApi").return_value
    functions_api.list_analysis_functions.return_value.functions = [
        MagicMock(**{"to_dict.return_value": e}) for e in entries
    ]
    functions_api.list_analysis_functions.return_value.total_count = len(entries)
    status = MagicMock(step_index=1, steps_total=1)
    status.status = revengai.BinaryTaskStatus.COMPLETED
    functions_api.get_functions_matching_status.return_value = status
    functions_api.get_functions_matches.return_value = MagicMock(matches=[])

    bv = MagicMock()
    target_function = MagicMock(start=0x1000, name="foo")
    bv.get_functions_containing.return_value = [target_function]

    feature = mcf_mod.MatchCurrentFunction(config)
    ok, result = feature.match_functions(bv, {"function": 0x1000})

    functions_api.list_analysis_functions.assert_called_once()
    call = functions_api.list_analysis_functions.call_args
    assert 42 in call.args or call.kwargs.get("analysis_id") == 42
    assert ok is True


def _run_matching(mocker, options, matches=()):
    mocker.patch("time.sleep")
    config = MagicMock()
    config.get_analysis_id.return_value = 42

    entries = [{"function_id": 7, "function_vaddr": 0x1000, "function_name": "foo"}]
    functions_api = mocker.patch.object(revengai, "FunctionsCoreApi").return_value
    functions_api.list_analysis_functions.return_value.functions = [
        MagicMock(**{"to_dict.return_value": e}) for e in entries
    ]
    functions_api.list_analysis_functions.return_value.total_count = len(entries)
    status = MagicMock(step_index=1, steps_total=1)
    status.status = revengai.BinaryTaskStatus.COMPLETED
    functions_api.get_functions_matching_status.return_value = status
    functions_api.get_functions_matches.return_value = MagicMock(matches=list(matches))

    bv = MagicMock()
    bv.get_functions_containing.return_value = [MagicMock(start=0x1000, name="foo")]
    bv.get_function_at.return_value = MagicMock(start=0x1000)

    _, result = mcf_mod.MatchCurrentFunction(config).match_functions(bv, {"function": 0x1000, **options})
    return functions_api.start_functions_matching.call_args.args[0], result


def test_match_current_function_sends_requested_results_per_function(mocker):
    body, _ = _run_matching(mocker, {"results_per_function": 5})

    assert body.results_per_function == 5


def test_match_current_function_defaults_results_per_function(mocker):
    body, _ = _run_matching(mocker, {})

    assert body.results_per_function == mcf_mod.DEFAULT_RESULTS_PER_FUNCTION == 5


def test_match_current_function_defaults_min_similarity(mocker):
    body, _ = _run_matching(mocker, {})

    assert body.min_similarity == mcf_mod.DEFAULT_MIN_SIMILARITY == 80


def test_match_current_function_returns_every_match(mocker):
    matched_functions = [
        MagicMock(function_name=name, similarity=99.0, confidence=99.0) for name in ("md5_process", "md5_init", "md5_finish")
    ]

    _, result = _run_matching(mocker, {}, [MagicMock(function_id=7, matched_functions=matched_functions)])

    assert [row["matched_function_name"] for row in result["data"]] == ["md5_process", "md5_init", "md5_finish"]


@pytest.mark.parametrize(
    "options, debug, include_user_debug, debug_types",
    [
        ({}, None, None, None),
        ({"debug_symbols": True}, True, False, ["SYSTEM"]),
        ({"debug_symbols": True, "user_debug_symbols": True}, True, True, ["SYSTEM", "USER"]),
        ({"user_debug_symbols": True}, None, None, None),
    ],
)
def test_match_current_function_sends_debug_symbols_filters(mocker, options, debug, include_user_debug, debug_types):
    body, _ = _run_matching(mocker, options)

    assert body.filters.debug == debug
    assert body.filters.include_user_debug == include_user_debug
    assert body.filters.debug_types == debug_types
