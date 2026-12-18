from app.reports.summary import _collect_numbers, direction_ok, find_ungrounded_numbers, normalize_text


def test_negative_growth_is_not_flagged():
    allowed = _collect_numbers({"growth": -28.4, "revenue": 462853.58})
    assert find_ungrounded_numbers("Revenue fell 28.4 percent.", allowed) == []


def test_minus_sign_form_is_accepted():
    allowed = _collect_numbers({"growth": -28.4})
    assert find_ungrounded_numbers("A change of -28.4 percent.", allowed) == []
    assert direction_ok("A change of -28.4 percent.", -28.4)


def test_invented_number_is_caught():
    allowed = _collect_numbers({"revenue": 462853.58})
    assert find_ungrounded_numbers("Revenue was 999.0.", allowed) == ["999.0"]


def test_wrong_direction_is_caught():
    assert not direction_ok("Revenue grew 28.4 percent.", -28.4)
    assert direction_ok("Revenue fell 28.4 percent.", -28.4)
    assert direction_ok("Revenue rose 5.0 percent.", 5.0)
    assert not direction_ok("Revenue fell 5.0 percent.", 5.0)


def test_undefined_growth_skips_direction():
    assert direction_ok("Revenue was 0 last week.", None)


def test_follow_up_is_not_an_increase():
    text = "Revenue fell 28.4 percent. Dormant merchants should be targeted for follow\u2011up."
    assert direction_ok(text, -28.4)


def test_real_failed_output_now_passes():
    # The exact summary that failed on the last run
    text = (
        "This week we processed 199 transactions with a success rate of 88.4%. "
        "Revenue this week was 462,853.58 INR compared with 646,527.48 INR last week, "
        "reflecting a growth percentage of -28.4%. "
        "The top five merchants by revenue were Palla-Mody (28,112.21 INR), "
        "Choudhary and Sons (28,000.26 INR), Salvi Ltd (25,697.31 INR), "
        "Kohli-Shetty (19,368.97 INR) and Kibe, Chaudry and Mitra (18,782.23 INR). "
        "There are 12 dormant merchants, meaning they have had no activity for at least "
        "21 days and should be targeted for follow\u2011up. "
        "Overall performance this week shows a dip in revenue while maintaining a high "
        "transaction success rate."
    )
    assert direction_ok(text, -28.4)


def test_other_metrics_do_not_trigger_revenue_check():
    # "rose" describes the success rate, not revenue, so it must not fail a revenue fall
    assert direction_ok("Revenue fell 5.0 percent while the success rate rose.", -5.0)

def test_typographic_characters_are_normalized():
    assert normalize_text("follow\u2011up, 462\u202f853") == "follow-up, 462 853"