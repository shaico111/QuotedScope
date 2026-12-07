# Manual prompt trials before the paid screen

On December 6, 2026, the team tried two synthetic support situations in manual ChatGPT and Mistral chats. Mistral Large 4 was the model reported for the Mistral runs. The ChatGPT model and mode were not confirmed. Each comparison used one output per prompt and was read against a known assignment. These are prompt diagnostics, separate from the later 16-call paid screen and the six controlled edit calls in [Method and runs](METHOD_AND_RUNS.md).

## Physical card delivery and virtual card setup

| Trial | What changed | Observed result |
| --- | --- | --- |
| A/B, ChatGPT | A specified `card_arrival` NOW and `getting_virtual_card` DONE. B added a situation paragraph naming the existing physical-card order, its nonarrival, and the virtual-card workaround. The intended labels, states, and other prompt text stayed fixed. | A asked “when my physical card is going to arrive”, leaving a general delivery estimate plausible. B said “my physical card still hasn't arrived” and asked for its location, supporting a specific current nonarrival issue. Both made virtual-card setup complete. |
| A2/B2, ChatGPT | Both supplied the same explicit scenario facts. A2 put them in a list and B2 in a paragraph. This is a description of the variant, not a verbatim prompt. | Each output named the ordered card that had not arrived, asked where it was, and described completed virtual-card setup. A2 avoided the slightly repetitive second mention of “physical card” in B2. |
| A2/B2, Mistral Large 4 | Repeated the same list-versus-paragraph comparison. | Both outputs kept the two topics and states. B2 was somewhat shorter, whereas the ChatGPT pair had favored A2 for wording. There was no consistent style advantage. |

Exact added paragraph in the saved B prompt:

> Situation: The customer is checking on a physical card that was ordered and still has not arrived. They created a virtual card in the app as a temporary workaround while waiting. They mention the virtual card to explain what they have done and want help only with locating the physical card.

The working choice was to keep explicit scenario facts and use the simpler list layout for the next diagnostic. The evidence concerns one delivery scenario and does not isolate the contribution of individual facts.

## A3: current question and postponed address update

A3 switched to a physical card expiring next month and a customer postponing a mailing-address update until after moving. Mistral and ChatGPT both asked now about automatic replacement (`card_about_to_expire`, NOW) and postponed the update (`edit_personal_details`, LATER). The future expiry date describes the event. The replacement question is already current.

Both manual edits below started from the Mistral A3 output. The edit instructions are summarized from the recorded design.

| Manual edit | What the outputs did | Consequence for later controls |
| --- | --- | --- |
| CONTRAST, LATER → NOW for the address update | Both kept the card question verbatim and made the address request current. Mistral omitted the move and asked for the change “in this conversation.” ChatGPT changed the upcoming move to “I've just moved.” | The target transition was clear. The move context changed, so neither output isolates request timing while preserving that fact. |
| PROBE, preserve both states while introducing a time cue | Both kept the card question NOW and the address update LATER. Mistral anchored “today” to signing a lease. ChatGPT anchored it to confirming the moving date. Each introduced one cue and no new banking request. | The scope of the cue was readable. The outputs changed different background events, so choose one common event when testing the effect of the time cue alone. |

These were small manual checks of topic recoverability, help timing, and edit fidelity. They did not establish a generator ranking, controlled cue effect, or human agreement result. The record identified REWORD as the next proposed manual check; the later six-call fixed-base experiment supplies the separate recorded REWORD evidence.

Provenance: the original A and B prompt files and the dated manual-trial decision record. The short quoted fragments are synthetic model outputs. The comparison does not reproduce source utterances, private app transcripts, or account details. [Later prompt variants](PROMPT_VARIANTS.md) · [Completed AI diagnostics](AI_CONVERSATIONS.md)
