from harness.leakage_audit import audit_train_stats_source


def test_rejects_test_prompts_in_fit_set():
    facts = [
        {"expressions": ["train_a", "train_b"]},
        {"expressions": ["test_x", "test_y"]},
    ]
    try:
        audit_train_stats_source(
            facts,
            train_ids=[0],
            test_ids=[1],
            prompt_to_row={"train_a": None, "test_x": None},
            rows_used_for_fit=["train_a", "test_x"],
        )
        raised = False
    except AssertionError:
        raised = True
    assert raised


def test_accepts_train_only():
    facts = [{"expressions": ["a", "b"]}, {"expressions": ["x"]}]
    out = audit_train_stats_source(
        facts, [0], [1], {"a": None, "x": None}, ["a", "b"]
    )
    assert out["passed"]