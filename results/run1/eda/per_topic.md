# Per-topic results on dev_eval standard messages (one seed; gold pending human validation)

Detection recall/F1 per topic; state accuracy with gold intents (oracle tagging).

| topic | type | support | single-intent recall | single-intent F1 | Model A recall | Model A F1 | Model A-12 recall | Model A-12 F1 | cue rules state acc | B main state acc | B CF state acc |
|---|---|---|---|---|---|---|---|---|---|---|---|
| activate_my_card | action | 12 | 0.5 | 0.667 | 0.833 | 0.909 | 0.917 | 0.957 | 0.833 | 1.0 | 1.0 |
| change_pin | action | 9 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.556 | 0.667 | 0.889 |
| cancel_transfer | action | 11 | 0.182 | 0.286 | 0.455 | 0.625 | 0.818 | 0.9 | 0.636 | 0.909 | 0.909 |
| request_refund | action | 8 | 0.0 | 0.0 | 0.5 | 0.615 | 0.875 | 0.933 | 0.625 | 0.75 | 0.875 |
| terminate_account | action | 7 | 0.143 | 0.25 | 0.714 | 0.833 | 1.0 | 1.0 | 0.714 | 0.857 | 0.857 |
| edit_personal_details | action | 7 | 0.0 | 0.0 | 0.714 | 0.833 | 0.714 | 0.833 | 0.857 | 0.857 | 0.857 |
| declined_card_payment | problem | 3 | 0.0 | 0.0 | 0.667 | 0.8 | 1.0 | 1.0 | 0.667 | 0.667 | 0.667 |
| transaction_charged_twice | problem | 11 | 0.909 | 0.952 | 1.0 | 1.0 | 1.0 | 1.0 | 0.909 | 0.909 | 1.0 |
| wrong_amount_of_cash_received | problem | 7 | 0.429 | 0.6 | 0.571 | 0.727 | 0.857 | 0.923 | 0.714 | 0.714 | 0.857 |
| exchange_rate | info | 9 | 0.0 | 0.0 | 0.889 | 0.941 | 1.0 | 1.0 | 0.667 | 0.778 | 0.889 |
| top_up_limits | info | 7 | 1.0 | 1.0 | 0.857 | 0.923 | 0.857 | 0.923 | 1.0 | 1.0 | 1.0 |
| country_support | info | 8 | 0.0 | 0.0 | 0.5 | 0.667 | 0.75 | 0.857 | 0.75 | 1.0 | 0.875 |
