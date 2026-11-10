"""The validator must accept good steps and reject broken ones with a clear message."""
import copy
import json

import pytest

from app import config
from app.llm.prompts.dsa_steps import validate

GOOD = json.loads((config.DATA_DIR / "sample_two_sum.json").read_text(encoding="utf-8"))


def broken(change):
    data = copy.deepcopy(GOOD)
    change(data)
    return data


def test_demo_problem_is_valid():
    validate(GOOD)


@pytest.mark.parametrize(
    "change, message",
    [
        (lambda d: d.pop("solution"), "missing key 'solution'"),
        (lambda d: d.update(difficulty="Super hard"), "difficulty"),
        (lambda d: d["steps"].pop(), "exactly 5"),
        (lambda d: d["steps"][1].pop("hint"), "step 2 is missing 'hint'"),
        (lambda d: d["steps"][0]["options"].pop(), "step 1 must have exactly 3 options"),
        (lambda d: d["steps"][2].update(answer=3), "step 3 'answer'"),
        (lambda d: d["steps"][2].update(answer=True), "step 3 'answer'"),
        (lambda d: d["solution"].pop("dry_run"), "solution is missing 'dry_run'"),
    ],
)
def test_broken_steps_are_rejected(change, message):
    with pytest.raises(ValueError, match=message):
        validate(broken(change))


def _demo():
    import copy
    import json

    from app import config
    return copy.deepcopy(json.loads((config.DATA_DIR / "sample_two_sum.json").read_text()))


def test_demo_has_trace_and_blanks_and_they_are_valid():
    from app.llm.prompts.dsa_steps import validate
    d = _demo()
    validate(d)
    assert len(d["trace"]["turns"]) == 4 and len(d["blanks"]["items"]) == 3
    code = d["blanks"]["code"]                           # filling the blanks gives the real solution
    for n, it in enumerate(d["blanks"]["items"], 1):
        code = code.replace(f"[[{n}]]", it["options"][it["answer"]])
    assert code == d["solution"]["code"]


def test_trace_and_blanks_are_optional_but_checked():
    import pytest

    from app.llm.prompts.dsa_steps import validate
    d = _demo()
    del d["trace"], d["blanks"]
    validate(d)                                          # old AI answers without them still work

    d = _demo(); d["blanks"]["code"] = d["blanks"]["code"].replace("[[2]]", "x")
    with pytest.raises(ValueError, match=r"\[\[2\]\]"):
        validate(d)
    d = _demo(); d["trace"]["turns"][0]["answer"] = 5
    with pytest.raises(ValueError, match="trace turn 1"):
        validate(d)
    d = _demo(); d["trace"]["turns"] = d["trace"]["turns"][:1]
    with pytest.raises(ValueError, match="2-6"):
        validate(d)


def test_blanks_must_rebuild_the_solution():
    import pytest

    from app.llm.prompts.dsa_steps import validate
    d = _demo(); d["blanks"]["items"][0]["answer"] = 0      # "x - target" is not in the real solution
    with pytest.raises(ValueError, match="solution.code"):
        validate(d)


def test_server_cuts_the_blanks_from_the_solution():
    import pytest

    from app.llm.prompts.dsa_steps import build_blanks, validate
    d = _demo(); del d["blanks"]["code"]               # what the AI now sends: items only
    validate(d)
    build_blanks(d)
    assert d["blanks"]["code"].count("[[1]]") == 1 and "target - x" not in d["blanks"]["code"]
    assert d["blanks"]["code"].replace("[[1]]", "target - x").replace("[[2]]", "need in seen").replace("[[3]]", "seen[x] = i") == d["solution"]["code"]

    d = _demo(); del d["blanks"]["code"]
    d["blanks"]["items"][0]["options"][1] = "not in the code"
    with pytest.raises(ValueError, match="blank 1"):
        validate(d)
