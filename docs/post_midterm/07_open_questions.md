# 07 · Open questions

Every question has a default. If nobody answers by the date, continue with the default and log it in
[README.md](README.md).

## Urgent, for the team

| ID | Question | Why it matters | Default | By |
| --- | --- | --- | --- | --- |
| **Q-T1** | Dates and talk length: not in Moodle, moved to Q-S4 | the plan depends on them | talk 11 January, repository 17 January, 15 minutes | 28 Dec |
| **Q-T3** | May we publish the generated messages and labels, and the human-written ones, after scoring? | the course asks for data; a clean clone cannot train today | publish 50 samples only | 5 Jan |
| **Q-T4** | Which licence for the code, and how do you want your contributions described? | both are missing | MIT for code; wording left empty for you to fill in | 5 Jan |

## For Shai

| ID | Question | Default |
| --- | --- | --- |
| Q-H1 | Can Liza get a private copy of the data and checkpoints (T0.1)? | yes, through a private shared folder |
| Q-H2 | Can you reserve about 6 hours between 29 December and 4 January for the test file? | yes, minimum size |
| Q-H3 | Should `main` stay at the midterm version until the end? | yes; one PR at the end |
| Q-H4 | May we install `peft` and try a small fine-tuned LLM if time remains? | only after E1–E3 are done |

## For Liza

| ID | Question | Default |
| --- | --- | --- |
| Q-L1 | You objected in the meeting that the dimensions do not fit questions and requests well. Do the action wording and rules 4–7 in file 02 solve that? | tested in the pilot |
| Q-L2 | Is `REFUSED_CLOSED` natural enough to keep? | keep; first to be dropped at G1 |
| Q-L3 | Same as Q-H2 | yes, minimum size |
| Q-L4 | Will you lead guide v2 and the training audit? | yes |

## For the lecturer

Three questions in order of value, and one about dates. We looked in the guides first and they do not answer them. None blocks the work.

| ID | Question | Default |
| --- | --- | --- |
| **Q-S1** | Is it acceptable to keep problem and information topics as intents, worded as an action ("investigate the declined payment")? | yes, keep all 12 |
| **Q-S2** | In time and completion: is time "when the customer wants the action", and is completion −1 only an explicit refusal, with "no answer yet" as 0? | yes, as in file 02 |
| **Q-S3** | Is comparing the joint model with the existing pipeline, both trained on the same data, the comparison you would like to see? | yes |
| **Q-S4** | On which date do we present, how long is the talk, and when is the repository due? Best asked in class on 28 December | 11 January, 15 minutes, 25 January |

Not worth asking: 12 or 13 heads (he computed 12 × 3 = 36 himself), numbers or classes (he said it is not mandatory).

**Draft message** (Hebrew, one paragraph as his guide recommends; not sent):

> שלום סשה, אנחנו שי וליזה מפרויקט QuotedScope (זיהוי כמה כוונות בהודעה אחת לבנק). בעקבות המשוב בהצגת האמצע הגדרנו לכל
> כוונה Polarity, Time ו־Completion, ורצינו לוודא שהבנו נכון לפני שאנחנו מייצרים דאטה: (1) האם אפשר להשאיר גם נושאים כמו
> "תשלום שנדחה" כשהם מנוסחים כפעולה שהלקוח רוצה מהבנק, למשל "לברר למה התשלום נדחה"? (2) אנחנו מגדירים Time לפי מתי הלקוח
> רוצה שהבנק יפעל, ו־Completion ‎−1 רק כשהבנק סירב במפורש; בקשה שטרם נענתה היא 0. האם זו הכוונה? (3) אנחנו מתכננים להשוות
> מודל מאוחד ל־Pipeline הקיים על אותו דאטה. האם זו ההשוואה שהיית רוצה לראות? בנוסף, באיזה
> תאריך נציג את הפרויקט הסופי, כמה זמן יש לכל הצגה, ומתי מועד הגשת הרפו? תודה רבה, שי וליזה

## Answered

| ID | Question | Answer |
| --- | --- | --- |
| Q-T2 | May generation use up to $9.50 of the $10 cap? | Yes (Shai, 24 December). Use the target sizes for generated data; the code now stops at $9.50 |
| Q-T5 | How were the December `dev_eval` sheets filled? | By hand (Shai, 24 December). The midterm description of two human annotators, state κ = 0.89, stands |

## Decided here, open to objection

| Decision | Where |
| --- | --- |
| Seven states out of 18 combinations | file 02 |
| Classes as the main output, continuous numbers as a committed comparison (E5) | file 04 |
| Both arms train the whole system, not only the tagger | file 04 |
| End-to-end pair accuracy as the primary RQ2 measure | file 04 |
| Recording and transcripts stay out of the public repository | file 01 |
