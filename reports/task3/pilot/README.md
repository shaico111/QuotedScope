# Eligibility pilot — blind annotation (Shai and Liza)

**Historical.** Annotation has stopped and these sheets are superseded. See the [Task 3 eligibility closeout](../stronger_candidate_closeout.md).

You each annotate ALL messages in your sheet, independently, seeing only the message. Messages are shuffled, in a
different order for each of you. Annotate each message on its own.

1. Fill every field as in the earlier annotation rounds (`docs/annotation_guide.md`): number of intents (0-3 or
   unclear); per intent: description, BANKING77 label (or unclear), status, polarity, timing, evidence span;
   naturalness (ok / not ok); `minutes_spent` per message (reading to finished annotation only); notes.
2. Do not discuss messages, and do not open `data/generated/pilot/` (it contains the intended labels).
3. When done, commit your sheet. Your annotations are then FROZEN: Claude computes agreement before anything is
   revealed. Only after both sheets are frozen do the intended labels and pair relations get revealed for step 2
   (pair validation) and adjudication; their time is recorded separately.
