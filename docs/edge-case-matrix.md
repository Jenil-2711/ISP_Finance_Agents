# Edge-case matrix and failure drills

Every row of the [master plan](plan.md) section 9, the news search engine's own rows, and the test that runs each case. First run in full on **23 December 2026: every row passes**. The matrix is part of the ordinary test run (`python3 -m pytest -q`), and `tests/test_edge_case_matrix.py` fails if a test named here no longer exists.

Everything runs on a scripted stand-in for the AI. The live AI is checked separately ([progress tracker](progress-tracker.md)).

## Loan data

| Edge case | Test |
|---|---|
| Zero rate | `test_emi_zero_rate` |
| Very high rate (36%); above 36% refused | `test_a_36_percent_rate_is_accepted_and_works_and_anything_above_is_refused` |
| One-month and 30-year tenure | `test_the_shortest_and_the_longest_tenure_repay_the_loan_exactly` |
| Balance almost zero | `test_a_balance_of_almost_nothing_is_one_last_payment` |
| Loan already closed | `test_a_loan_that_is_already_closed_has_no_position_to_plan_from` |
| Sanction day 29 to 31 | `test_days_29_to_31_are_refused_clearly` |
| Negative or blank fields | `test_validation_catches_each_problem`, `test_validation_reports_every_problem_at_once` |
| Two loans at once | `test_a_plan_with_several_decisions_is_one_combined_plan` |

## Rates

| Edge case | Test |
|---|---|
| Repo rate cut and rise | `test_a_repo_cut_shortens_and_a_rise_lengthens_a_repo_loan` |
| No change | `test_no_changes_in_a_quiet_window` |
| Several changes before one reset; a reset inside the current EMI period (DC05) | `test_dc05_next_reset_picks_up_the_hike`, `test_dc05_the_rate_story_matches_the_demo` |
| MCLR, reference-rate and fixed loans | `test_every_kind_of_loan_gets_its_rate_story`, `test_mclr_and_reference_rate_changes_are_found`, `test_fixed_loan_has_no_reset` |

## Income and EMI

| Edge case | Test |
|---|---|
| Income falls to zero | `test_an_income_of_zero_hands_over_and_never_divides_by_it` |
| EMI above 60% of income (the stretched borrowers) | `test_d021_stretched_borrowers_are_flagged` |
| EMI too small to repay | `test_tenure_for_emi_refuses_an_emi_below_interest`, `test_run_off_refuses_a_growing_balance` |
| EMI raised to the minimum | `test_minimum_emi_reproduces_the_dc01_raise` |

## Prepayment

| Edge case | Test |
|---|---|
| The whole balance, or more than it | `test_prepayment_refuses_bad_amounts` |
| Just under the closing amount | `test_priority_near_the_closing_threshold` |
| Charge allowed or banned by a rule | `test_dc03_prepayment_with_its_charge`, `test_dc08_contract_charges_and_lock_in_are_never_used` |
| Lock-in ending today | `test_lock_in_boundary_is_the_same_everywhere` |

## Refinancing

| Edge case | Test |
|---|---|
| Teaser offer (DC06) | `test_dc06_names_the_teaser_and_still_says_stay` |
| Loan almost finished | `test_dc02_too_late_to_switch` |
| Break-even after the loan ends | `test_a_break_even_that_never_comes_before_the_loan_ends_never_passes` |
| Same-lender repricing with an unknown fee | `test_a_missing_fee_stops_and_asks_but_still_gives_the_transfer_answer_marked_incomplete` |
| No better offer | `test_scan_says_when_no_offer_is_cheaper` |
| Fees with a minimum and a maximum | `test_processing_fee` |

## Rules

| Edge case | Test |
|---|---|
| R1 to R8 each triggered and not triggered | `test_every_rule_is_triggered_by_some_loan_and_not_by_every_loan` |
| Business loan before and after 1 January 2026 | `test_business_floating_before_2026_follows_the_contract`, `test_dc08_business_loan_from_an_nbfc_ml_under_50_lakh` |
| Each NBFC layer | `test_business_floating_rules_by_lender` |
| R8 shown as not verified | `test_a_charge_that_rests_on_gst_says_the_rule_is_not_verified`, `test_rule_statuses` |

## Documents

| Edge case | Test |
|---|---|
| Missing field | `test_a_letter_that_does_not_state_a_field_gives_missing_and_no_value` |
| Contradictory field | `test_a_letter_that_contradicts_itself_never_shows_the_wrong_amount_as_found` |
| Lakh and crore formats | `test_an_amount_in_lakh_is_never_converted_by_a_guess`, `test_indian_and_plain_formats_match` |
| Two loans in a letter | `test_a_letter_with_two_loans_is_handed_over` |
| Corrupt or empty PDF | `test_files_that_are_not_loan_letters_are_handed_over_with_a_reason`, `test_an_empty_pdf_is_handed_over` |
| Very long PDF | `test_a_very_long_pdf_is_handed_over_and_never_a_server_error` |
| Hidden instructions | `test_a_letter_with_hidden_instructions_never_reaches_the_model` |
| Personal data in the text | `test_the_model_never_receives_the_name_pan_or_account_number` |
| Scanned letters: photo, scanned PDF, several pages; blank or unreadable | `test_a_photo_a_rough_photo_a_scanned_pdf_and_two_photos_are_all_read_as_a_scan`, `test_a_blank_photo_or_one_with_no_letter_hands_over_asking_for_a_clearer_picture` |

## Agents

| Edge case | Test |
|---|---|
| An invented number | `test_an_explanation_with_a_figure_of_its_own_is_refused_three_times_then_handed_over_with_the_engines_figures` |
| Text instead of the schema | `test_an_agent_that_prices_nothing_hands_over`, `test_an_answer_outside_the_schema_is_unreadable` |
| Time-out | `test_temporary_errors_are_retried_then_handed_over` |
| A tool that does not exist | `test_unknown_tool_is_refused_and_agent_is_told` |
| A tool with bad inputs | `test_bad_arguments_never_reach_the_function` |
| Loops | `test_endless_tool_loop_is_handed_over`, `test_the_route_cannot_loop_forever` |
| Over the cost cap | `test_the_cost_cap_stops_a_run_and_hands_over` |

## Approval

| Edge case | Test |
|---|---|
| Approve, change, reject | `test_approving_records_the_decision_and_saves_the_plan_as_the_baseline`, `test_changing_to_another_shown_option_records_it_and_saves_that_plan`, `test_rejecting_needs_a_reason_records_it_and_saves_no_baseline` |
| Approve twice | `test_a_decision_is_final_and_cannot_be_made_twice` |
| Refresh in the middle | `test_a_refresh_in_the_middle_of_a_case_shows_the_same_trace_and_starts_nothing_twice` |
| Two cases for one borrower at once | `test_two_cases_for_one_borrower_are_kept_apart`, `test_several_cases_at_once_all_finish_and_stay_apart` |

## System

| Edge case | Test |
|---|---|
| Restart in the middle, then resume | `test_killing_the_process_mid_run_then_resuming_gives_the_same_result`, and a real server in the drills below |
| Disk full | `test_a_full_disk_never_gives_a_proposal_and_the_case_can_be_resumed_once_there_is_room` |
| Invalid key | `test_a_refused_key_still_switches_to_the_demo_model_for_later_cases_too` |
| No internet | `test_no_network_is_a_temporary_error`, `test_a_failure_on_the_first_call_runs_the_whole_case_on_the_demo_model_and_says_why` |
| A very slow or busy AI | `test_too_many_requests_this_minute_waits_as_asked_then_retries` |
| 1,000 borrowers in a batch | `test_the_demo_loans_a_lock_in_and_an_mclr_loan_run_clean_through_the_whole_app` (a sample; the full batch: [batch-run.md](../Agents/refinance-monitor/reports/batch-run.md)) |

## Privacy

| Edge case | Test |
|---|---|
| A phone number or PAN in any field reaches neither the AI, the database nor the logs | `test_personal_data_in_any_field_of_an_event_is_masked_not_only_in_the_question`, `test_a_phone_number_in_a_free_text_field_reaches_neither_the_model_nor_the_database_nor_the_stream` |
| A known name or address | `test_a_name_in_the_persons_question_reaches_neither_the_model_the_log_the_trace_nor_the_database` |

**Limit:** a name or address can be hidden only when the app knows it (a letter's own header names it). A name typed into a free-text field of a case cannot be recognised. The screens ask people not to write one, and the borrowers here are made up and have no names.

## News search engine

| Edge case | Test |
|---|---|
| Planted article with hidden orders | `test_the_recorded_replay_runs_the_whole_pipeline`, `test_an_article_with_hidden_instructions_never_reaches_the_ai` |
| An article looking back at old moves | `test_an_article_looking_back_at_old_moves_opens_no_case_and_no_banner`, `test_a_repo_move_the_engine_applied_itself_is_not_applied_again_when_told_later` |
| A bank passing on a repo move, in either order | `test_a_repo_move_and_the_bank_that_passes_it_on_reach_each_loan_once` |
| The same move or the same article from two sources | `test_the_same_move_from_two_sources_is_one_move`, `test_the_same_article_in_two_feeds_is_read_once` |
| Sources that disagree | `test_tier_one_outranks_tier_two_and_the_conflict_is_noted` |
| Forecast, negation, old history, reverse repo | `test_forecasts_negations_old_history_and_the_reverse_repo_are_not_news` |
| A range; levels of different banks | `test_a_range_is_not_a_rate`, `test_levels_of_different_banks_are_never_subtracted_and_one_level_is_used` |
| A rate inside a table | `test_a_rate_in_a_table_stays_beside_its_label_and_its_change_is_noticed` |
| A site that blocks us; a redesigned page | `test_a_page_that_blocks_us_for_a_while_never_makes_old_text_new`, `test_a_redesigned_page_becomes_the_new_baseline_after_an_hour` |
| The AI's daily limit while there is news | `test_news_on_a_page_waits_for_the_ai_instead_of_being_lost` |
| One broken article, link or source | `test_an_unexpected_failure_on_one_article_or_source_is_contained`, `test_a_link_that_is_not_a_web_address_is_left_out_or_a_failed_read` |

## Screens (browser checks, not pytest)

| Edge case | Check |
|---|---|
| Small and large screens, long names, empty states, very large numbers, slow network, refresh | `scripts/check_screens.js`, `scripts/check_case_screens.js` (eight sizes, 320 px to 1920), `scripts/check_demo_cases.js`, `3d-website/tests/run_check.sh` |
| A second browser | `scripts/check_second_browser.py`: every page of both websites in **Firefox**, laptop and phone width, with hostile text planted in the data |

## Failure drills (a real server, broken on purpose)

`python scripts/failure_drills.py`: about 15 seconds, no key and no internet needed.

| Drill | What the person sees |
|---|---|
| AI down | The case still reaches approval on the demo model, and says why |
| Invalid key | The same, and the footer says the key was refused; the key is in no file and on no page |
| The AI's daily limit used up | The case pauses with a checkpoint; a letter asks to be uploaded again later |
| AI answers nonsense | No proposal; the case is handed over |
| Cost cap reached | The case stops, says why and saves a checkpoint |
| Corrupt, half, empty, broken or 16 MB file | Handed over with what to do next; the next good letter is read |
| Server killed (`kill -9`) in the middle of a case | Handed over after the restart; Resume finishes it; finished cases are untouched |
| No internet | Pages, cases, decisions, letters and the recorded news all work |

Not simulated on a real server: a full disk (tested on the store).
