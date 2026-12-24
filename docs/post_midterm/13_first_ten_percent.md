# 13 · The first ten percent of run2, to read

For **Shai and Liza**. 31 of the 305 train assignments were tried; 67 messages were accepted and are listed here. The rest of run2 is
**not** generated until both of you approve.

**How to read.** For each message ask: could a customer have written this, and are the labels right? Meanings of the states:
[guide](../annotation_guide_v2.md). `Rewording` must keep the meaning of the base; `Edit` must change only the matter in **bold**.
Note the number of any message that looks wrong. About 30 to 40 minutes. Read the messages before the last section, which has the
assistant's opinion.

## Messages

### 0000

**1 · Base** — `change_pin` CONTESTED; `activate_my_card` CONTESTED

> Hello, I’ve just moved and received my replacement card at the new address, but the branch said it can’t be activated because I missed the 14-day activation window. Please have someone else review that, because I’d like it activated. They also told me I can’t change the PIN on this card, which doesn’t seem right to me, so please arrange for that to be done as well.

**2 · Rewording** — `change_pin` CONTESTED; `activate_my_card` CONTESTED

> I’ve recently moved and my replacement card was sent to my new address, but the branch said it couldn’t be activated because I’d missed the 14-day deadline. I’d like that decision looked at by someone else, as I want the card activated. They also told me they can’t change the PIN on this card, which I don’t think is correct, so please arrange for that too.

### 0020

**3 · Base** — `declined_card_payment` DEFERRED; `edit_personal_details` REVERSAL

> Hi, I’m writing because I tried to pay for train tickets with my card today and the payment didn’t go through. I’d like that looked into once the ticket office has released the booking, as I’m worried it may be linked to my account. Also, my home address was changed to my partner’s flat, and I’m unhappy with how that’s left things, so I’d like the previous address put back.

**4 · Rewording** — `declined_card_payment` DEFERRED; `edit_personal_details` REVERSAL

> Hello, I tried to buy train tickets with my card today, but the payment didn’t go through. Please look into it once the ticket office has released the booking, as I think it may be linked to my account. Also, my home address was changed to my partner’s flat, and I’m not happy with that, so I’d like the old address put back.

**5 · Edit** — `declined_card_payment` DEFERRED; **`edit_personal_details` UNWANTED**

> Hi, I’m writing because I tried to pay for train tickets with my card today and the payment didn’t go through. I’d like that looked into once the ticket office has released the booking, as I’m worried it may be linked to my account. Please keep my home address as it is and don’t update it to my partner’s flat when you deal with this, because the booking needs to stay under my current details.

### 0030

**6 · Base** — `transaction_charged_twice` CONTESTED; `exchange_rate` FULFILLED

> I was checking the card purchase from last week because the same payment was charged twice on my account, and your team reviewed it but rejected the claim. I don’t accept that answer and would like someone else at the bank to look at it. I also asked which exchange rate you use, and the explanation you sent was clear, so that part is resolved.

**7 · Rewording** — `transaction_charged_twice` CONTESTED; `exchange_rate` FULFILLED

> I checked a card purchase from last week because the same charge showed up twice on my account. Your team reviewed my claim and turned it down, and I want another person at the bank to take a look. I also asked which exchange rate you use, and the explanation you sent answered that clearly, so that part is settled.

**8 · Edit** — `transaction_charged_twice` CONTESTED; **`exchange_rate` ACTIVE**

> I was checking the card purchase from last week because the same payment was charged twice on my account, and your team reviewed it but rejected the claim. I don’t accept that answer and would like someone else at the bank to look at it. I also want to know which exchange rate you use for card purchases, because I can’t find that anywhere in the statement.

### 0040

**9 · Base** — `cancel_transfer` ACTIVE

> I sent a transfer about ten minutes ago for my rent payment, but it’s been sitting there and hasn’t gone through yet, so please cancel it before it leaves my account.

**10 · Rewording** — `cancel_transfer` ACTIVE

> I made a rent transfer around ten minutes ago, but it hasn’t gone out yet. Please stop it before it leaves my account.

**11 · Edit** — **`cancel_transfer` UNWANTED**

> I sent a transfer about ten minutes ago for my rent payment, and I was going to ask you to stop it, but I’ve changed my mind and want it to go through.

### 0060

**12 · Base** — `change_pin` ACTIVE

> I sent the form to have my debit card PIN changed last week, but the new code hasn’t been set yet and I still can’t use the card at the terminal. Could you sort out the PIN change and let me know once it has been updated?

**13 · Rewording** — `change_pin` ACTIVE

> I sent in the debit card PIN change form last week, but the new PIN hasn’t been put through yet, so I still can’t use the card at a terminal. Please update the PIN and let me know when it’s done.

**14 · Edit** — **`change_pin` DEFERRED**

> I sent the form to have my debit card PIN changed last week, but please don’t do it yet. Once I’ve received my new residence permit from the authorities, I’d like the PIN changed so I can use the card at the terminal.

### 0070

**15 · Base** — `change_pin` REFUSED_CLOSED; `declined_card_payment` CONTESTED

> You told me you can’t change my card PIN, so I’ve found another way and consider that request withdrawn. On the card payment that went through as declined, I was told there’s nothing you can do, but I’ve since got the merchant’s receipt showing the amount was accepted, so I’d like that refusal looked at again.

**16 · Rewording** — `change_pin` REFUSED_CLOSED; `declined_card_payment` CONTESTED

> You said you can’t change my card PIN, so I’ve found another way and consider that request withdrawn. For the card payment that was declined, I was told there was nothing you could do, but I’ve now got the merchant’s receipt showing the amount was accepted, so please look at that refusal again.

**17 · Edit** — **`change_pin` FULFILLED**; `declined_card_payment` CONTESTED

> Thanks for changing my card PIN and sorting that out for me. On the card payment that was declined, I was told nothing could be done, but I’ve now got the merchant’s receipt showing the amount was accepted, so could you look at that refusal again?

### 0080

**18 · Base** — `activate_my_card` REVERSAL; `cancel_transfer` CONTESTED

> I activated my new card last week, but my situation has changed and I need it deactivated again. Also, I asked to stop the transfer that already went out, but the bank said it couldn’t be canceled; that reason doesn’t apply anymore, so please try again and cancel it.

**19 · Rewording** — `activate_my_card` REVERSAL; `cancel_transfer` CONTESTED

> I turned on my new card last week, but my circumstances have changed and I need it turned off again. I also asked you to stop a transfer that had already been sent, and I was told it couldn’t be stopped; that reason doesn’t fit anymore, so please look at it again and cancel it.

**20 · Edit** — **`activate_my_card` FULFILLED**; `cancel_transfer` CONTESTED

> My new card has been activated, so that part is sorted. Also, I asked to stop the transfer that already went out, but the bank said it couldn’t be canceled; that reason doesn’t apply anymore, so please try again and cancel it.

### 0090

**21 · Base** — `exchange_rate` FULFILLED; `wrong_amount_of_cash_received` ACTIVE; `edit_personal_details` REFUSED_CLOSED

> I'm sorting a trip and your answer about which exchange rate you use for card payments is enough, thanks. The cash machine in the station was meant to give me £80 but only paid out £60, so please look into that. Also, you checked my address change and said no, so I'll leave it.

**22 · Rewording** — `exchange_rate` FULFILLED; `wrong_amount_of_cash_received` ACTIVE; `edit_personal_details` REFUSED_CLOSED

> Thanks for getting back to me about which exchange rate you use for card payments—that's all I needed on that one. The cash machine at the station should have given me £80 but it only paid out £60, so please look into that. You also checked my address change and said no, so I'll leave it.

**23 · Edit** — `exchange_rate` FULFILLED; **`wrong_amount_of_cash_received` CONTESTED**; `edit_personal_details` REFUSED_CLOSED

> I'm sorting a trip and your answer about which exchange rate you use for card payments is enough, thanks. The cash machine in the station was meant to give me £80 but only paid out £60, and you said you can't change it because I didn't report it in time, so please have someone else look at that. Also, you checked my address change and said no, so I'll leave it.

### 0100

**24 · Base** — `country_support` FULFILLED; `activate_my_card` CONTESTED; `transaction_charged_twice` CONTESTED

> Quick update: the country question is sorted — I asked which countries your card works in and you answered that already. My new card still isn’t activated though; you rejected the activation request, but I’ve since uploaded the utility bill you asked for, so please review it again. Also, you refused my claim about the shop charge that hit my card twice for the same groceries; that reason doesn’t fit anymore because I sent the receipt showing one purchase was billed two times, so please check it again.

**25 · Rewording** — `country_support` FULFILLED; `activate_my_card` CONTESTED; `transaction_charged_twice` CONTESTED

> The question about where your card works is already sorted, so I’m only following up on the other two things. You turned down my request to activate the new card, but I’ve now uploaded the utility bill you asked for, so please take another look. You also rejected my claim about the shop purchase that was charged twice for the same groceries, and I’ve sent the receipt showing one purchase was billed two times, so please review that again.

**26 · Edit** — **`country_support` ACTIVE**; `activate_my_card` CONTESTED; `transaction_charged_twice` CONTESTED

> Please tell me which countries the card works in. You turned down my card activation request, but I’ve uploaded the utility bill you asked for, so please look at it again. You also rejected my claim about the grocery shop charge that was billed twice for one purchase, and I’ve sent the receipt showing that, so please review it again.

### 0110

**27 · Base** — `change_pin` ACTIVE; `top_up_limits` FULFILLED

> Hi there, quick one — you already sorted my question about how much I can put onto the account, so thanks for that. The one thing I still need is for you to change the PIN on my card; I’ve got the card here and I’d like it reset to a new PIN for me. Cheers.

**28 · Rewording** — `change_pin` ACTIVE; `top_up_limits` FULFILLED

> Thanks for sorting out my question about how much I can load onto the account. The only thing left is to reset the PIN on my card — I’ve got the card with me and want it changed to a new PIN.

**29 · Edit** — `change_pin` ACTIVE; **`top_up_limits` ACTIVE**

> Hi there, quick one — I need to know how much I can put onto the account, and how often I’m allowed to top it up. The one thing I still need is for you to change the PIN on my card; I’ve got the card here and I’d like it reset to a new PIN for me. Cheers.

### 0120

**30 · Base** — `declined_card_payment` REFUSED_CLOSED; `transaction_charged_twice` ACTIVE; `cancel_transfer` REFUSED_CLOSED

> I tried to pay for my train ticket and the card payment didn’t go through, but support said they can’t look into it because the 3DS window had already expired, so I’ll leave it. The café lunch I bought yesterday got charged twice on my card, and I need that checked. I also sent a transfer to the wrong utility account by mistake, but I was told it can’t be cancelled once it’s gone through, so I’ll leave that too.

**31 · Rewording** — `declined_card_payment` REFUSED_CLOSED; `transaction_charged_twice` ACTIVE; `cancel_transfer` REFUSED_CLOSED

> I tried to pay for my train ticket and the card payment wouldn’t go through, but the bank said they couldn’t check it because the 3DS window had already expired, so I’ll leave it. Yesterday my café lunch was charged twice on my card, and I need that looked into. I also sent a transfer to the wrong utility account by mistake, but I was told it can’t be cancelled once it’s gone through, so I’ll leave that too.

**32 · Edit** — **`declined_card_payment` FULFILLED**; `transaction_charged_twice` ACTIVE; `cancel_transfer` REFUSED_CLOSED

> My train ticket card payment didn’t go through, but the bank has already sorted that out, so I don’t need anything further on it. The café lunch I bought yesterday got charged twice on my card, and I need that checked. I also sent a transfer to the wrong utility account by mistake, but I was told it can’t be cancelled once it’s gone through, so I’ll leave it too.

### 0130

**33 · Base** — `declined_card_payment` ACTIVE

> Hi, I tried to pay with my card at the supermarket just now, but it was declined and the payment didn't go through. Please look into it and fix whatever is blocking the card. Thanks.

**34 · Rewording** — `declined_card_payment` ACTIVE

> I just tried to use my card to pay at the supermarket, and the transaction was turned down so the payment never went through. Could you check what is stopping it and sort it out for me?

**35 · Edit** — **`declined_card_payment` DEFERRED**

> Hi, I tried to pay with my card at the supermarket just now, but it was declined and the payment didn't go through. Once the supermarket has tried it again on their side, please look into why my card is being blocked and sort it out. Thanks.

### 0140

**36 · Base** — `request_refund` ACTIVE

> Hi, I’m really frustrated about the charge from last week for the jacket I ordered. The seller never sent it, so I need you to reverse that payment and refund me for it, because the money has not been returned yet.

**37 · Rewording** — `request_refund` ACTIVE

> Hello, I’m upset about a charge from last week for a jacket I ordered, since the seller never sent it. Please reverse that payment and issue a refund, because I haven’t gotten the money back yet.

**38 · Edit** — **`request_refund` UNWANTED**

> Hi, I’m disputing the charge from last week for the jacket I ordered since the seller never sent it, but please do not refund that payment as part of the dispute. I only want the charge handled through the claim, not credited back separately.

### 0150

**39 · Base** — `top_up_limits` ACTIVE; `activate_my_card` UNWANTED; `wrong_amount_of_cash_received` DEFERRED

> I need to know whether there’s a cap on how much I can add to the account or how many top-ups I can make. Please don’t activate the new card; I’ve changed my mind after asking for it. And once the shop sends the CCTV, I want the cash machine checked because it gave me £20 less than I asked for.

**40 · Rewording** — `top_up_limits` ACTIVE; `activate_my_card` UNWANTED; `wrong_amount_of_cash_received` DEFERRED

> Can you tell me whether there’s a limit on how much I can pay into the account or how many times I can top it up? I asked for a new card earlier, but I’ve changed my mind, so please don’t activate it. Once the shop sends the CCTV, I want the cash machine checked because it gave me £20 less than I withdrew.

**41 · Edit** — `top_up_limits` ACTIVE; **`activate_my_card` ACTIVE**; `wrong_amount_of_cash_received` DEFERRED

> I need to know whether there’s a cap on how much I can add to the account or how many top-ups I can make. Please activate the new card I asked for; I haven’t been able to use it yet. And once the shop sends the CCTV, I want the cash machine checked because it gave me £20 less than I asked for.

### 0160

**42 · Base** — `terminate_account` ACTIVE; `transaction_charged_twice` CONTESTED

> I moved over to a different bank, so please close my old account and send me confirmation when it’s done. Also, you rejected my claim about the card payment from 14 June, but that takeaway was charged twice on my statement, so I need that second debit reversed. I’m not asking about anything else.

**43 · Rewording** — `terminate_account` ACTIVE; `transaction_charged_twice` CONTESTED

> I’ve switched to another bank, so please shut down my old account and send me confirmation once it’s closed. You also turned down my dispute for the card payment on 14 June, but that takeaway was taken out of my account twice, so I want the second debit put back. That’s all I’m asking for.

**44 · Edit** — `terminate_account` ACTIVE; **`transaction_charged_twice` REFUSED_CLOSED**

> I moved over to a different bank, so please close my old account and send me confirmation when it’s done. Also, you looked into the card payment from 14 June and said no, even though that takeaway was charged twice on my statement, so I’ll leave it. I’m not asking about anything else.

### 0170

**45 · Base** — `request_refund` CONTESTED; `activate_my_card` REFUSED_CLOSED

> After moving last month, I ordered a desk online and it never arrived, but you said the refund can't be done because I reported it after the chargeback deadline. Please have someone else review that decision. Also, I asked to activate my new debit card and was told no after the address check failed, so I won't take it any further.

**46 · Rewording** — `request_refund` CONTESTED; `activate_my_card` REFUSED_CLOSED

> I moved last month and bought a desk online that never showed up, but I was told the refund couldn’t be processed because I reported it after the chargeback deadline. Please have someone else take another look at that. I also tried to get my new debit card activated, but I was told no after the address check didn’t pass, and I won’t take it any further.

**47 · Edit** — `request_refund` CONTESTED; **`activate_my_card` CONTESTED**

> After moving last month, I ordered a desk online and it never arrived, but you said the refund can't be done because I reported it after the chargeback deadline. Please have someone else review that decision. Also, I asked to activate my new debit card, but someone at the bank said no after the address check failed, and I think that was a mistake so please activate it.

### 0180

**48 · Base** — `terminate_account` REVERSAL; `request_refund` UNWANTED

> After moving back home following my separation, I’ve realised I need the current account I closed last month to be reopened, as my salary and bills are going through it again. I also noticed the “refund pending” line on the train ticket payment, and I don’t want that purchase sent back to my card.

**49 · Rewording** — `terminate_account` REVERSAL; `request_refund` UNWANTED

> Since moving back home after my separation, I’ve realised I need the current account I shut last month opened again because my salary and bills are going through it once more. I also saw a “refund pending” note on the train ticket payment and I don’t want that transaction reversed onto my card.

**50 · Edit** — `terminate_account` REVERSAL; **`request_refund` ACTIVE**

> After moving back home following my separation, I’ve realised I need the current account I closed last month to be reopened, as my salary and bills are going through it again. I also noticed the train ticket payment is still showing as pending, and I need that purchase refunded because the trip was cancelled, but nothing has been credited back to my card yet.

### 0190

**51 · Base** — `wrong_amount_of_cash_received` REFUSED_CLOSED; `edit_personal_details` CONTESTED

> Hi, I’m writing in a rush. I used the cash machine to take out £200, but it only gave me £180, and the branch has already said no to correcting that, so please consider my request withdrawn. Also, I’ve been told my surname on file can’t be updated after your review, which seems wrong since I sent the marriage certificate, and I’d like that changed. Thanks.

**52 · Rewording** — `wrong_amount_of_cash_received` REFUSED_CLOSED; `edit_personal_details` CONTESTED

> Hello, I’m writing in a hurry. I took £200 from the cash machine, but it only paid out £180, and the branch has already said they won’t correct it, so please consider my request withdrawn. I’ve also been told my surname on file can’t be changed after your review, even though I sent my marriage certificate, and I want that updated.

**53 · Edit** — **`wrong_amount_of_cash_received` FULFILLED**; `edit_personal_details` CONTESTED

> Hi, I’m writing in a rush. I used the cash machine to take out £200, but it only paid out £180, and that has already been sorted, so I’m only mentioning it to separate it from the other issue. Also, I’ve been told my surname on file can’t be updated after your review, which seems wrong since I sent the marriage certificate, and I’d like that changed. Thanks.

### 0200

**54 · Base** — no matter

> Thanks for sending both items so quickly — they arrived today, and I’ve got everything I needed. I really appreciate it.

### 0210

**55 · Base** — `country_support` ACTIVE; `activate_my_card` CONTESTED; `declined_card_payment` REFUSED_CLOSED

> Can you tell me which countries my card works in? I also sent my new passport and proof of address, but support said the new card can’t be activated, so I’d like that decision reviewed. On top of that, a card payment I tried was declined, and after you looked into it you said no; I’ve stopped asking for it.

**56 · Rewording** — `country_support` ACTIVE; `activate_my_card` CONTESTED; `declined_card_payment` REFUSED_CLOSED

> Could you tell me which countries my card works in? I’ve already sent my new passport and proof of address, but you said the new card can’t be activated, so please look at that again. One card payment I made was declined, you checked it and said no, so I’ve stopped asking about it.

**57 · Edit** — **`country_support` DEFERRED**; `activate_my_card` CONTESTED; `declined_card_payment` REFUSED_CLOSED

> After I finish the identity check, I’ll need to know which countries my card works in. I also sent my new passport and proof of address, but support said the new card can’t be activated, so I’d like that decision reviewed. On top of that, a card payment I tried was declined, and after you looked into it you said no; I’ve stopped asking for it.

### 0220

**58 · Base** — `top_up_limits` DEFERRED; `exchange_rate` DEFERRED; `transaction_charged_twice` ACTIVE

> My card payment for the train tickets has gone through twice on the same receipt, so I need that looked into and sorted. Once my payroll lands, I’ll need to know how many times I can top up the account. After I’ve moved the pounds over, I’ll also need to ask which exchange rate you use for converting it.

**59 · Rewording** — `top_up_limits` DEFERRED; `exchange_rate` DEFERRED; `transaction_charged_twice` ACTIVE

> My card was charged twice for the train ticket receipt, so please check that and put it right. After my salary comes in, I’ll need to know how many times I can add money to the account. Once I’ve transferred the pounds across, I also need to ask which exchange rate you apply.

**60 · Edit** — `top_up_limits` DEFERRED; `exchange_rate` DEFERRED; **`transaction_charged_twice` FULFILLED**

> Thanks for sorting out the train ticket payment that showed up twice on the same receipt. Once my payroll lands, I’ll need to know how many times I can top up the account. After I’ve moved the pounds over, I’ll also need to ask which exchange rate you use for converting it.

### 0230

**61 · Base** — `wrong_amount_of_cash_received` CONTESTED; `edit_personal_details` REFUSED_CLOSED; `exchange_rate` FULFILLED

> Before my Barcelona trip and after moving flats, I withdrew €60 from an ATM but it only paid out €40, and the refund was turned down because I reported it after your 7-day limit; I’ve now found the ATM receipt, so I’d like that looked at again. On my address change you said no without a utility bill, fair enough, I accept that. Your reply about which exchange rate you use for card payments was helpful, so that’s all sorted.

### 0240

**62 · Base** — `edit_personal_details` CONTESTED; `terminate_account` REFUSED_CLOSED

> Hi, I need you to review my surname change again — I sent in my marriage certificate, but I was told it can’t be updated. I also asked to close the account and was told that can’t be done, and I’ve stopped asking for that one since I’ve moved everything else over.

### 0250

**63 · Base** — `activate_my_card` REVERSAL

> I had my new card activated last week after receiving it, but my circumstances have changed since then and I need it deactivated again. Please disable that card and leave it unusable.

### 0260

**64 · Base** — `change_pin` CONTESTED

> I went in to have my card PIN changed, but the branch turned me away because I didn’t have the paper slip they said is required after a PIN reset, even though I’ve already got the card and ID with me. I’d like that PIN change done without the extra form getting in the way.

### 0280

**65 · Base** — `transaction_charged_twice` DEFERRED; `activate_my_card` REFUSED_CLOSED

> On my weekend trip, the cafe charge shows up twice on my statement, so I’d like that looked at next Tuesday. The new debit card couldn’t be activated because my passport copy was past the 90-day limit, and I’ve sorted another way to pay, so fair enough, I accept that.

### 0290

**66 · Base** — `cancel_transfer` REVERSAL

> Hi, please ignore my earlier request to stop the transfer I scheduled for today — I made a mistake and need it to go through after all. Can you release it again?

### 0300

**67 · Base** — `cancel_transfer` UNWANTED

> I just saw the message about stopping outgoing transfers and it made me nervous, because I already sent that payment and I do not want it canceled or reversed. Please leave that transfer alone; I only called because I thought the notice might mean it was going to be pulled back.

## Results

| | |
| --- | --- |
| Base messages accepted | 28 of 31 |
| Complete families (base, rewording, edit) | 19 of 22 planned |
| Cost | $0.28 for the first version, $0.41 for three rewrites of 13 assignments |

| State | Planned mentions (base) | Accepted (base) | Accepted (all messages) |
| --- | --- | --- | --- |
| `ACTIVE` | 11 | 11 | 31 |
| `DEFERRED` | 7 | 5 | 16 |
| `FULFILLED` | 5 | 5 | 15 |
| `CONTESTED` | 16 | 14 | 35 |
| `REFUSED_CLOSED` | 13 | 10 | 21 |
| `UNWANTED` | 3 | 3 | 8 |
| `REVERSAL` | 6 | 5 | 9 |

## The assistant's opinion (read last)

The assistant wrote the prompts, so this is not an independent check.

| Message | Problem |
| --- | --- |
| 38 | Makes no sense: disputes a charge but does not want the money back |
| 66 | Label in doubt: "ignore my earlier request" sounds as if the transfer was never cancelled (`UNWANTED`), "release it again" as if it was (`REVERSAL`) |
| 18, 19, 20 | Labels right, but "that reason doesn't apply anymore" never says which reason |

So 65 of 67 are usable in the assistant's view, three of them weak.

**What was fixed after the first version.** `REFUSED_CLOSED` was often rejected, because the writer gave up on a matter without saying that the bank had refused.

| Instruction to the writer | Accepted base mentions | Messages with a "leave it" phrase |
| --- | --- | --- |
| first version | 5 of 13 | 8 of 14 |
| say the refusal and the giving up | 12 of 13 | **23 of 23** |
| the same, stock phrases forbidden | 7 of 13 | 0 of 13 |
| **each assignment gets one of eight ways to give up (used)** | 10 of 13 | 7 of 19 |

The second version accepted the most, but a model could learn the phrase instead of the meaning. The same trap may exist for other states, so the
EDA must look for repeated phrases per state.

## Decision

| | Shai | Liza |
| --- | --- | --- |
| Approve the full run (yes / no / after changes) | | |
| Numbers of messages that look wrong | | |

With unchanged prompts these messages are reused and the remaining run costs about $2.9. $5.05 of the $14.25 is spent.
