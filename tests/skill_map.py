"""Which tests check which skill (skills/README.md), and which tests check each independent-review finding.

`scripts/test_each_skill.py` uses this map to run every skill's tests on their own and write
docs/skill-test-report.md. `tests/test_skill_map.py` checks the map: every skill with code has
tests, every test named here exists, and every engine test belongs to at least one skill.
"""

P = "tests/test_engine_planning.py"
R = "tests/test_engine_replanning.py"
W = "tests/test_engine_watching.py"
U = "tests/test_rules.py"
G = "tests/test_guards_and_reliability.py"
L = "tests/test_loan_math.py"


def _t(file: str, *names: str) -> list[str]:
    return [f"{file}::{n}" for n in names]


# Skills whose code waits for something else; they have no tests yet.
WAITING = {
    "read-loan-document": "AI model choice (Day 8-10)",
    "confirm-loan-details": "user interface (Day 11)",
    "recommend-loan-plan": "AI model choice (Day 8)",
    "choose-calculations-for-event": "AI model choice (Day 8)",
    "recommend-refinance-decision": "AI model choice (Day 8)",
    "explain-result": "AI model choice (Day 8)",
    "request-human-approval": "user interface (Day 11)",
}

SKILL_TESTS: dict[str, list[str]] = {
    # A. Taking in a loan
    "mask-personal-data": _t(W, "test_mask_hides_every_kind_of_personal_data", "test_mask_keeps_loan_facts",
                             "test_mask_lookup_is_private", "test_mask_catches_indian_formats_and_whole_names",
                             "test_mask_catches_more_formats", "test_mask_leaves_loan_facts_alone", "test_mask_is_fast_on_long_text"),
    "validate-loan-details": _t(W, "test_every_dataset_loan_is_valid", "test_validation_catches_each_problem",
                                "test_days_29_to_31_are_refused_clearly", "test_lock_in_months_is_checked",
                                "test_validation_reports_every_problem_at_once", "test_fixed_loan_must_not_have_a_benchmark"),
    "classify-loan-for-rules": _t(W, "test_dc08_business_loan_rules", "test_floating_personal_and_fixed_rules",
                                  "test_business_loans_before_2026_get_r4_not_r5", "test_no_business_loan_is_given_reset_rights",
                                  "test_fixed_bank_loan_is_not_flagged_for_the_benchmark_rule",
                                  "test_old_bank_loan_is_flagged_for_the_external_benchmark_rule",
                                  "test_unclear_purpose_asks_the_person", "test_dc08_business_loan_rules") + _t(U, "test_rule_statuses"),
    "link-benchmark-rate": _t(W, "test_dc05_sanction_rate", "test_link_flags_a_different_stated_rate",
                              "test_link_refuses_a_date_before_the_history"),
    "build-borrower-profile": _t(P, "test_dc07_profile", "test_profile_income_override_and_zero_income",
                                 "test_emi_share_rounds_half_up"),
    # B. Planning
    "calculate-emi": _t(P, "test_emi_known_values") + _t(L, "test_emi_hand_worked_example", "test_emi_zero_rate",
                                                         "test_emi_repays_within_tenure"),
    "build-amortisation-schedule": _t(P, "test_schedule_matches_simulation_for_every_loan",
                                      "test_schedule_matches_stored_values_for_every_loan", "test_full_schedules_end_at_zero_and_add_up",
                                      "test_schedule_rows_follow_each_other", "test_dc05_tenure_stretched",
                                      "test_constant_rate_schedule_takes_exactly_the_tenure")
                                   + _t(R, "test_run_off_matches_the_full_schedule_for_every_loan", "test_position_matches_stored_values",
                                        "test_run_off_refuses_a_growing_balance")
                                   + _t(R, "test_run_off_refuses_to_pass_the_maximum")
                                   + _t(L, "test_small_residual_is_cleared", "test_residual_of_one_rupee_or_more_is_kept"),
    "calculate-total-cost": _t(P, "test_processing_fee", "test_total_cost_adds_fees_and_interest",
                               "test_total_cost_refuses_an_unfinished_schedule", "test_negative_and_zero_amounts"),
    "solve-tenure-or-amount": _t(P, "test_tenure_for_emi_inverts_emi", "test_tenure_for_emi_dc05",
                                 "test_tenure_for_emi_refuses_an_emi_below_interest", "test_tenure_for_emi_refuses_above_the_maximum",
                                 "test_max_principal_is_the_largest_that_fits", "test_max_principal_recovers_dc01")
                              + _t(L, "test_months_to_repay_rejects_emi_below_interest"),
    "check-affordability": _t(P, "test_d021_stretched_borrowers_are_flagged", "test_affordability_levels",
                              "test_affordability_replacing_a_loan", "test_emi_share_rounds_half_up"),
    "compare-loan-offers": _t(P, "test_offers_are_ranked_by_total_cost", "test_offers_eligibility_filters",
                              "test_offers_drop_expired_offers", "test_offers_drop_too_long_tenure"),
    # C. Watching
    "detect-benchmark-change": _t(W, "test_december_repo_hike_is_found", "test_mclr_and_reference_rate_changes_are_found",
                                  "test_no_changes_in_a_quiet_window", "test_a_gap_in_rate_data_stops_the_check"),
    "calculate-next-reset-rate": _t(W, "test_dc05_next_reset_picks_up_the_hike", "test_dc01_already_reset",
                                    "test_fixed_loan_has_no_reset"),
    "detect-life-events": _t(W, "test_dc04_bonus_is_picked_up", "test_events_come_in_date_order_and_bad_events_stop"),
    "scan-better-offers": _t(W, "test_dc01_switching_pays", "test_dc02_too_late_to_switch",
                             "test_a_foreclosure_charge_makes_switching_harder", "test_scan_says_when_no_offer_is_cheaper",
                             "test_scan_respects_the_lock_in"),
    "raise-refinance-alert": _t(W, "test_should_alert"),
    "report-loan-status": _t(W, "test_dc05_status"),
    # D. Re-planning
    "replan-rate-change": _t(R, "test_emi_to_finish_in_is_the_smallest_that_fits", "test_emi_to_finish_in_with_falling_rates",
                             "test_emi_to_finish_in_on_a_fixed_loan", "test_emi_to_finish_in_never_relies_on_a_later_raise",
                             "test_dc05_rate_change_options", "test_switch_to_fixed_option", "test_rate_change_refuses_a_target_past_the_maximum",
                             "test_rate_change_options_say_if_affordable_and_name_the_direction"),
    "replan-part-prepayment": _t(R, "test_dc03_prepayment_with_its_charge", "test_prepayment_matches_the_schedule_rules",
                                 "test_prepayment_refuses_bad_amounts", "test_dc08_contract_charges_and_lock_in_are_never_used",
                                 "test_prepaying_in_a_lock_in_is_refused",
                                 "test_a_prepayment_amount_means_the_same_in_every_tool_all_the_money_spent_charge_included"),
    "compare-prepay-vs-invest": _t(R, "test_prepay_vs_invest_at_zero_return_adds_up", "test_prepay_vs_invest_break_even_at_the_loan_rate",
                                   "test_prepay_vs_invest_keeps_the_buffer_and_needs_a_stated_basis",
                                   "test_prepay_vs_invest_takes_the_charge_out", "test_prepay_vs_invest_reports_the_net_saving",
                                   "test_prepaying_in_a_lock_in_is_refused", "test_buffer_is_kept_without_savings_and_cannot_be_negative"),
    "replan-income-drop": _t(R, "test_income_drop_stretching"),
    "replan-income-rise": _t(R, "test_income_rise_options", "test_income_rise_checks_affordability", "test_income_rise_refuses_a_cut"),
    "enforce-minimum-emi": _t(R, "test_minimum_emi_reproduces_the_dc01_raise", "test_minimum_emi_leaves_a_big_enough_emi_alone",
                              "test_minimum_emi_at_the_maximum_tenure_hands_over", "test_emi_to_finish_in_never_relies_on_a_later_raise")
                           + _t(P, "test_dc01_emi_was_raised_by_the_minimum_emi_rule"),
    "calculate-moratorium-interest": _t(R, "test_moratorium_interest_is_simple_interest_month_by_month")
                                     + _t(P, "test_education_moratorium_is_added_to_the_opening_balance"),
    "prioritise-loan-prepayment": _t(R, "test_return_on_prepayment_of_a_plain_loan_is_its_rate", "test_return_on_prepayment_can_be_negative",
                                     "test_dc07_order", "test_priority_drops_loans_in_lock_in_and_handles_closing",
                                     "test_dc08_contract_charges_and_lock_in_are_never_used", "test_priority_near_the_closing_threshold",
                                     "test_a_free_loan_passes_a_chain_of_close_charged_ones"),
    # E. Scenarios
    "build-scenario-set": _t(R, "test_standard_scenarios"),
    "run-scenarios": _t(R, "test_scenarios_move_the_right_way", "test_benchmark_scenarios_do_not_touch_a_fixed_loan",
                        "test_a_failed_scenario_is_recorded_and_the_rest_run", "test_a_scenario_past_the_maximum_is_recorded_as_failed"),
    "compare-scenarios": _t(R, "test_compare_scenarios_orders_by_impact", "test_compare_scenarios_marks_unaffordable_rows",
                            "test_a_failed_scenario_is_recorded_and_the_rest_run"),
    # F. Refinancing
    "calculate-switching-cost": _t(W, "test_switching_cost_parts", "test_switching_cost_refuses_negatives") + _t(U, "test_gst_helpers"),
    "calculate-refinance-break-even": _t(W, "test_break_even_adds_up", "test_no_saving_means_never"),
    "check-break-even-margin": _t(W, "test_margin_limits", "test_no_saving_means_never"),
    "check-same-lender-repricing": _t(U, "test_repricing_uses_the_lenders_repo_spread",
                                      "test_no_mclr_loan_gains_from_repricing_right_after_the_hikes",
                                      "test_repricing_pays_when_repo_pricing_was_cheaper", "test_repricing_says_who_may_switch",
                                      "test_repricing_refuses_a_repo_loan", "test_repricing_is_not_open_during_a_lock_in",
                                      "test_repricing_without_the_fee_stops_and_asks_instead_of_using_zero"),
    # G. Rule checks
    "check-prepayment-charge-rules": _t(U, "test_every_nbfc_hfc_and_fintech_lender_has_a_layer", "test_floating_personal_loans_never_pay_a_charge",
                                        "test_dc03_fixed_loan_pays_its_contract_charge_plus_gst", "test_dc03_foreclosure_uses_its_own_rate",
                                        "test_dc08_business_loan_from_an_nbfc_ml_under_50_lakh", "test_business_floating_rules_by_lender",
                                        "test_business_floating_before_2026_follows_the_contract", "test_unknown_lender_layer_hands_over",
                                        "test_allowed_terms_follow_the_rules_not_the_contract")
                                     + _t(R, "test_lock_in_boundary_is_the_same_everywhere")
                                     + _t(W, "test_blank_charges_pass_checks_and_rules_alike"),
    "flag-rule-breaches": _t(U, "test_dc08_contract_terms_are_flagged", "test_breaches_across_the_dataset", "test_clean_loans_have_no_breaches",
                             "test_post_2019_bank_loan_on_mclr_is_flagged", "test_bank_loan_on_a_reference_rate_after_2019_is_flagged"),
    # H. Explaining and deciding
    "verify-explanation-numbers": _t(G, "test_every_kind_of_number_is_found", "test_a_wrong_bare_number_fails",
                                     "test_small_prose_numbers_are_ignored", "test_units_and_kinds_are_checked",
                                     "test_years_and_lakh_that_match_pass", "test_exact_numbers_pass", "test_rounded_number_fails",
                                     "test_made_up_numbers_fail", "test_indian_and_plain_formats_match", "test_text_without_numbers_passes",
                                     "test_more_wrong_numbers_fail", "test_right_numbers_still_pass", "test_number_check_is_fast_and_bounded"),
    "record-decision": _t(G, "test_decisions_are_saved_and_never_edited", "test_an_override_needs_a_reason",
                          "test_personal_data_is_never_saved", "test_more_personal_data_is_never_saved", "test_a_clean_reason_with_numbers_is_saved",
                          "test_keys_and_numbers_with_personal_data_are_refused"),
    "save-plan-baseline": _t(G, "test_baselines_replace_but_keep_the_old_one"),
    # I. Safety and reliability
    "screen-prompt-injection": _t(G, "test_attacks_are_blocked", "test_a_normal_sanction_letter_is_clean", "test_documents_are_wrapped_as_data",
                                  "test_real_letters_are_not_blocked", "test_reworded_attacks_are_blocked"),
    "hand-over-to-person": _t(G, "test_hand_over_saves_a_checkpoint_and_a_note", "test_hand_over_masks_and_never_fails_on_personal_data"),
    "retry-failed-step": _t(G, "test_temporary_errors_are_retried_with_growing_waits", "test_retry_stops_at_the_limit_and_hands_over",
                            "test_other_errors_are_not_retried"),
    "save-checkpoint": _t(G, "test_checkpoints_and_resume", "test_hand_over_saves_a_checkpoint_and_a_note",
                          "test_hand_over_masks_and_never_fails_on_personal_data"),
    "log-and-cap-cost": _t(G, "test_log_is_masked", "test_log_stays_readable_with_long_numbers", "test_budget_stops_at_the_caps",
                           "test_run_log_needs_known_data_and_masks_keys"),
}

# The 22 findings of the first independent review (12 December 2026) and the tests that now check each fix.
FINDING_TESTS: dict[str, tuple[str, list[str]]] = {
    "H1": ("Prepayment ranking near a full payoff", _t(R, "test_priority_near_the_closing_threshold")),
    "H2": ("Re-planning used contract charges the rules forbid", _t(R, "test_dc08_contract_charges_and_lock_in_are_never_used")
           + _t(U, "test_allowed_terms_follow_the_rules_not_the_contract")),
    "H3": ("Lock-in taken from the contract, not the rules", _t(R, "test_dc08_contract_charges_and_lock_in_are_never_used",
                                                                "test_priority_drops_loans_in_lock_in_and_handles_closing")),
    "H4": ("Wrong rules listed for business loans", _t(W, "test_dc08_business_loan_rules", "test_business_loans_before_2026_get_r4_not_r5",
                                                      "test_no_business_loan_is_given_reset_rights")),
    "H5": ("Personal data reached saved records and logs", _t(W, "test_mask_catches_indian_formats_and_whole_names")
           + _t(G, "test_more_personal_data_is_never_saved", "test_hand_over_saves_a_checkpoint_and_a_note",
                "test_log_stays_readable_with_long_numbers")),
    "M1": ("EMI to finish on time was not the smallest", _t(R, "test_emi_to_finish_in_with_falling_rates", "test_emi_to_finish_in_on_a_fixed_loan",
                                                           "test_emi_to_finish_in_never_relies_on_a_later_raise")),
    "M2": ("An EMI below the interest was accepted", _t(R, "test_run_off_refuses_a_growing_balance")),
    "M3": ("Losses on prepaying showed as a fixed -1%", _t(R, "test_return_on_prepayment_can_be_negative")),
    "M4": ("Number checker missed per cent, years, lakh, words and mixed kinds", _t(G, "test_units_and_kinds_are_checked",
                                                                                     "test_years_and_lakh_that_match_pass")),
    "M5": ("Hidden-instruction screen missed rewordings", _t(G, "test_attacks_are_blocked", "test_a_normal_sanction_letter_is_clean")),
    "M6": ("Loan checks let through dates and lock-ins the engine crashes on", _t(W, "test_days_29_to_31_are_refused_clearly",
                                                                                  "test_lock_in_months_is_checked")),
    "M7": ("Two lock-in tests disagreed", _t(R, "test_lock_in_boundary_is_the_same_everywhere")),
    "M8": ("Prepayment skills ignored the lock-in", _t(R, "test_prepaying_in_a_lock_in_is_refused")),
    "M9": ("Run log could corrupt itself", _t(G, "test_log_stays_readable_with_long_numbers")),
    "M10": ("Weak tests and untested paths", _t(W, "test_dc08_business_loan_rules", "test_break_even_adds_up",
                                                "test_a_foreclosure_charge_makes_switching_harder", "test_mclr_and_reference_rate_changes_are_found",
                                                "test_scan_says_when_no_offer_is_cheaper")
            + _t(U, "test_repricing_pays_when_repo_pricing_was_cheaper")
            + _t(R, "test_dc07_order", "test_income_drop_stretching", "test_priority_near_the_closing_threshold",
                 "test_lock_in_boundary_is_the_same_everywhere", "test_emi_to_finish_in_with_falling_rates",
                 "test_run_off_refuses_a_growing_balance")
            + _t(G, "test_more_personal_data_is_never_saved")),
    "M11": ("Missing skill steps (25, 23, 31)", _t(R, "test_income_rise_checks_affordability", "test_prepay_vs_invest_reports_the_net_saving",
                                                    "test_compare_scenarios_marks_unaffordable_rows")),
    "L1": ("Two percentages rounded half-even", _t(P, "test_emi_share_rounds_half_up")),
    "L2": ("Repricing read the wrong date and skipped the R6 condition", _t(U, "test_repricing_uses_the_lenders_repo_spread",
                                                                             "test_repricing_says_who_may_switch")),
    "L3": ("Negative amounts accepted; fee charged on no loan", _t(P, "test_negative_and_zero_amounts")),
    "L4": ("Checkpoints of one run mixed with another's", _t(G, "test_checkpoints_and_resume")),
    "L5": ("Bank loan on a reference rate not flagged", _t(U, "test_bank_loan_on_a_reference_rate_after_2019_is_flagged")),
    "L6": ("Fixed bank loans flagged for the benchmark rule", _t(W, "test_fixed_bank_loan_is_not_flagged_for_the_benchmark_rule")),
}

# The findings of the second independent review (12 December 2026) and the tests that check each fix.
SECOND_REVIEW_TESTS: dict[str, tuple[str, list[str]]] = {
    "N1": ("Saved records let personal data through in keys and numbers", _t(G, "test_keys_and_numbers_with_personal_data_are_refused")),
    "N2": ("Run log and hand-over saved names", _t(G, "test_run_log_needs_known_data_and_masks_keys", "test_hand_over_masks_and_never_fails_on_personal_data")),
    "N3": ("GSTIN (holding the PAN) and other formats not masked", _t(W, "test_mask_catches_more_formats")),
    "N4": ("Number checker passed decimal years, number words, lacs and lost signs",
           _t(G, "test_more_wrong_numbers_fail", "test_right_numbers_still_pass")),
    "N5": ("Offer scan suggested switching during a lock-in", _t(W, "test_scan_respects_the_lock_in")),
    "N6": ("Screen blocked real letters and missed rewordings", _t(G, "test_real_letters_are_not_blocked", "test_reworded_attacks_are_blocked")),
    "N7": ("Rates written with @ were hidden as emails", _t(W, "test_mask_leaves_loan_facts_alone")),
    "N8": ("Blank charge fields passed the checks, then crashed the rules", _t(W, "test_blank_charges_pass_checks_and_rules_alike")),
    "N9": ("A chosen end date or EMI could pass the maximum tenure", _t(R, "test_rate_change_refuses_a_target_past_the_maximum",
                                                                         "test_run_off_refuses_to_pass_the_maximum",
                                                                         "test_a_scenario_past_the_maximum_is_recorded_as_failed")),
    "N10": ("The savings buffer was ignored without a savings figure", _t(R, "test_buffer_is_kept_without_savings_and_cannot_be_negative")),
    "N11": ("Hand-over could fail on personal data", _t(G, "test_hand_over_masks_and_never_fails_on_personal_data")),
    "N12": ("Tests that restated the code", _t(R, "test_prepay_vs_invest_reports_the_net_saving", "test_return_on_prepayment_can_be_negative",
                                                 "test_emi_to_finish_in_on_a_fixed_loan", "test_emi_to_finish_in_never_relies_on_a_later_raise",
                                                 "test_compare_scenarios_marks_unaffordable_rows")
            + _t(U, "test_repricing_says_who_may_switch")),
    "N13": ("Rate-change options did not say if affordable", _t(R, "test_rate_change_options_say_if_affordable_and_name_the_direction")),
    "N14": ("Skill map linked tests that never called the skill", ["tests/test_skill_map.py::test_every_linked_test_calls_its_skill"]),
    "N15": ("Tie-break missed a chain of close loans", _t(R, "test_a_free_loan_passes_a_chain_of_close_charged_ones")),
    "N16": ("Negative amounts still accepted in places", _t(R, "test_income_rise_refuses_a_cut", "test_buffer_is_kept_without_savings_and_cannot_be_negative")
            + _t(W, "test_switching_cost_refuses_negatives")),
    "N17": ("Repricing ignored a lock-in; option named 'raise' when it lowered the EMI",
            _t(U, "test_repricing_is_not_open_during_a_lock_in") + _t(R, "test_rate_change_options_say_if_affordable_and_name_the_direction")),
    "N18": ("Very long text could make the checks slow", _t(W, "test_mask_is_fast_on_long_text") + _t(G, "test_number_check_is_fast_and_bounded")),
}

# First-review findings that the second review found only partly fixed, and the second-review
# findings that completed them.
COMPLETED_BY = {"H5": ["N1", "N2", "N3", "N11"], "M4": ["N4"], "M5": ["N6"], "M6": ["N8"], "M10": ["N12", "N14"]}

# The functions that carry out each skill. tests/test_skill_map.py checks that every test linked to a
# skill really calls at least one of them (directly, or through a fixture or helper in the same file).
SKILL_FUNCTIONS: dict[str, set[str]] = {
    "mask-personal-data": {"mask"},
    "validate-loan-details": {"validate_loan"},
    "classify-loan-for-rules": {"classify"},
    "link-benchmark-rate": {"link_benchmark"},
    "build-borrower-profile": {"build_profile", "profile"},
    "calculate-emi": {"emi"},
    "build-amortisation-schedule": {"schedule", "constant_rate_schedule", "run_off", "position_from_row", "pos", "pay_one_month"},
    "calculate-total-cost": {"total_cost", "processing_fee"},
    "solve-tenure-or-amount": {"tenure_for_emi", "max_principal", "months_to_repay"},
    "check-affordability": {"affordability"},
    "compare-loan-offers": {"compare_offers"},
    "detect-benchmark-change": {"benchmark_changes"},
    "calculate-next-reset-rate": {"next_reset"},
    "detect-life-events": {"new_events"},
    "scan-better-offers": {"scan_offers", "scan"},
    "raise-refinance-alert": {"should_alert"},
    "report-loan-status": {"loan_status"},
    "replan-rate-change": {"replan_rate_change", "emi_to_finish_in"},
    "replan-part-prepayment": {"replan_part_prepayment"},
    "compare-prepay-vs-invest": {"prepay_vs_invest"},
    "replan-income-drop": {"replan_income_drop"},
    "replan-income-rise": {"replan_income_rise"},
    "enforce-minimum-emi": {"minimum_emi", "emi_to_finish_in", "schedule"},
    "calculate-moratorium-interest": {"moratorium_interest", "schedule"},
    "prioritise-loan-prepayment": {"prioritise_prepayment", "return_on_prepayment", "order_choices"},
    "build-scenario-set": {"standard_scenarios"},
    "run-scenarios": {"run_scenarios"},
    "compare-scenarios": {"compare_scenarios"},
    "calculate-switching-cost": {"switching_cost", "charge", "split_with_charge"},
    "calculate-refinance-break-even": {"break_even"},
    "check-break-even-margin": {"break_even_margin"},
    "check-same-lender-repricing": {"same_lender_repricing"},
    "check-prepayment-charge-rules": {"prepayment_charge", "allowed_terms", "check"},
    "flag-rule-breaches": {"find_breaches"},
    "verify-explanation-numbers": {"verify_numbers", "find_numbers"},
    "record-decision": {"record_decision"},
    "save-plan-baseline": {"save_baseline", "current_baseline"},
    "screen-prompt-injection": {"screen_input", "wrap_document"},
    "hand-over-to-person": {"hand_over"},
    "retry-failed-step": {"with_retry"},
    "save-checkpoint": {"save_checkpoint", "last_checkpoint", "next_skill", "hand_over"},
    "log-and-cap-cost": {"RunLog", "Budget"},
}
