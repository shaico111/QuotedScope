# Round 3 · QS-38 to QS-52

Fifteen kits with 120 new situations, in the V2 format of [round 2](../round2/). Give each person one file. The three-language TXT is the default. The chat files and the Word file contain the same eight situations.

**Send them in number order.** Earlier kits hold more of the intent and state combinations that had few or no scored outside messages, or that the models often got wrong.

| Send | Kits | Why |
| --- | --- | --- |
| First | QS-38 to QS-42 | include all ten combinations with no scored outside message so far |
| Next | QS-43 to QS-47 | repeat these and other rare combinations with new stories |
| Last | QS-48 to QS-52 | complete the coverage: with them every one of the 66 valid combinations occurs at least once |

Half of the situations have one matter, 45 have two and 15 have three. The descriptions avoid standard banking terms such as *exchange rate* and *top up*, because writers tend to repeat the words they are shown.

- [scenarios.csv](scenarios.csv) holds the texts in Hebrew, Russian and English. Keep it away from anyone who labels the replies.
- The intended answers are not in the repository. Label each reply from its own text.
- The initial comparison covered QS-01 to QS-30. We also compared the 120 situations here with all 56 in [QS-31 to QS-37](../qs31-37/scenarios.csv). None of the 6,720 pairs per language matched after normalizing Unicode, case, punctuation and spacing.
- We ranked pairs by TF-IDF cosine similarity on character four-grams in each language. Some stories overlap despite different wording. For example, K37-02 and K40-01 both describe a double charge followed by a bank refusal and a cash repayment by the merchant. Consider this overlap when splitting examples for evaluation.

| Kit | Three languages | Word |
| --- | --- | --- |
| QS-38 | [TXT](chat/HE_RU_EN/QS_38_Chat_HE_RU_EN_V2.txt) | [Word](word/QS_38_V2.docx) |
| QS-39 | [TXT](chat/HE_RU_EN/QS_39_Chat_HE_RU_EN_V2.txt) | [Word](word/QS_39_V2.docx) |
| QS-40 | [TXT](chat/HE_RU_EN/QS_40_Chat_HE_RU_EN_V2.txt) | [Word](word/QS_40_V2.docx) |
| QS-41 | [TXT](chat/HE_RU_EN/QS_41_Chat_HE_RU_EN_V2.txt) | [Word](word/QS_41_V2.docx) |
| QS-42 | [TXT](chat/HE_RU_EN/QS_42_Chat_HE_RU_EN_V2.txt) | [Word](word/QS_42_V2.docx) |
| QS-43 | [TXT](chat/HE_RU_EN/QS_43_Chat_HE_RU_EN_V2.txt) | [Word](word/QS_43_V2.docx) |
| QS-44 | [TXT](chat/HE_RU_EN/QS_44_Chat_HE_RU_EN_V2.txt) | [Word](word/QS_44_V2.docx) |
| QS-45 | [TXT](chat/HE_RU_EN/QS_45_Chat_HE_RU_EN_V2.txt) | [Word](word/QS_45_V2.docx) |
| QS-46 | [TXT](chat/HE_RU_EN/QS_46_Chat_HE_RU_EN_V2.txt) | [Word](word/QS_46_V2.docx) |
| QS-47 | [TXT](chat/HE_RU_EN/QS_47_Chat_HE_RU_EN_V2.txt) | [Word](word/QS_47_V2.docx) |
| QS-48 | [TXT](chat/HE_RU_EN/QS_48_Chat_HE_RU_EN_V2.txt) | [Word](word/QS_48_V2.docx) |
| QS-49 | [TXT](chat/HE_RU_EN/QS_49_Chat_HE_RU_EN_V2.txt) | [Word](word/QS_49_V2.docx) |
| QS-50 | [TXT](chat/HE_RU_EN/QS_50_Chat_HE_RU_EN_V2.txt) | [Word](word/QS_50_V2.docx) |
| QS-51 | [TXT](chat/HE_RU_EN/QS_51_Chat_HE_RU_EN_V2.txt) | [Word](word/QS_51_V2.docx) |
| QS-52 | [TXT](chat/HE_RU_EN/QS_52_Chat_HE_RU_EN_V2.txt) | [Word](word/QS_52_V2.docx) |
