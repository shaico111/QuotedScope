# 13 · The first ten percent of run2, to read

For **Shai and Liza**. 31 of the 305 train assignments were tried; 61 messages were accepted and are listed here. The rest of run2 is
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

### 0050

**12 · Base** — `country_support` DEFERRED; `activate_my_card` REVERSAL; `wrong_amount_of_cash_received` REFUSED_CLOSED

> I used the new card once, but the payment came out wrong, so I’d like it deactivated again. At the ATM yesterday I asked for €200 and it only gave me €180; support said they can’t adjust it because I reported it after the deadline, so I’m dropping that. I’ll come back later with my question about which countries the card works in.

**13 · Rewording** — `country_support` DEFERRED; `activate_my_card` REVERSAL; `wrong_amount_of_cash_received` REFUSED_CLOSED

> I tried the new card once, but the payment went through wrong, so please deactivate it again. Yesterday at an ATM I asked for €200 and only €180 came out; support said they can’t change it because I reported it too late, so I’m leaving that. I’ll come back later with my question about which countries the card works in.

**14 · Edit** — `country_support` DEFERRED; **`activate_my_card` FULFILLED**; `wrong_amount_of_cash_received` REFUSED_CLOSED

> I asked for the new card to be activated, and it’s working now, so that’s all sorted. At the ATM yesterday I asked for €200 and it only gave me €180; support said they can’t adjust it because I reported it after the deadline, so I’m dropping that. I’ll come back later with my question about which countries the card works in.

### 0060

**15 · Base** — `change_pin` ACTIVE

> I sent the form to have my debit card PIN changed last week, but the new code hasn’t been set yet and I still can’t use the card at the terminal. Could you sort out the PIN change and let me know once it has been updated?

**16 · Rewording** — `change_pin` ACTIVE

> I sent in the debit card PIN change form last week, but the new PIN hasn’t been put through yet, so I still can’t use the card at a terminal. Please update the PIN and let me know when it’s done.

**17 · Edit** — **`change_pin` DEFERRED**

> I sent the form to have my debit card PIN changed last week, but please don’t do it yet. Once I’ve received my new residence permit from the authorities, I’d like the PIN changed so I can use the card at the terminal.

### 0070

**18 · Base** — `change_pin` REFUSED_CLOSED; `declined_card_payment` CONTESTED

> I’ve sorted the PIN another way, so please forget that one — you told me it can’t be changed and I’m dropping it. The card payment I tried for the hotel was declined, and when I asked about it I was told nothing could be done. I’ve since got the receipt from them, so I’d like that refusal looked at again.

**19 · Rewording** — `change_pin` REFUSED_CLOSED; `declined_card_payment` CONTESTED

> I’ve sorted the PIN through another route, so please leave that one there — you said it couldn’t be changed, and I’m not pursuing it. My hotel card payment was declined, and when I queried it I was told there was nothing that could be done. I’ve since got their receipt, so I’d like that refusal looked at again.

**20 · Edit** — **`change_pin` FULFILLED**; `declined_card_payment` CONTESTED

> Thanks for changing the card PIN for me — that’s all sorted and I appreciate it. The card payment I tried for the hotel was declined, and when I asked about it I was told nothing could be done. I’ve since got the receipt from them, so I’d like that refusal looked at again.

### 0080

**21 · Base** — `activate_my_card` REVERSAL; `cancel_transfer` CONTESTED

> I activated my new card last week, but my situation has changed and I need it deactivated again. Also, I asked to stop the transfer that already went out, but the bank said it couldn’t be canceled; that reason doesn’t apply anymore, so please try again and cancel it.

**22 · Rewording** — `activate_my_card` REVERSAL; `cancel_transfer` CONTESTED

> I turned on my new card last week, but my circumstances have changed and I need it turned off again. I also asked you to stop a transfer that had already been sent, and I was told it couldn’t be stopped; that reason doesn’t fit anymore, so please look at it again and cancel it.

**23 · Edit** — **`activate_my_card` FULFILLED**; `cancel_transfer` CONTESTED

> My new card has been activated, so that part is sorted. Also, I asked to stop the transfer that already went out, but the bank said it couldn’t be canceled; that reason doesn’t apply anymore, so please try again and cancel it.

### 0090

**24 · Base** — `exchange_rate` FULFILLED; `wrong_amount_of_cash_received` ACTIVE; `edit_personal_details` REFUSED_CLOSED

> Thanks for clarifying the exchange rate you use for card payments abroad. The main issue is the cash machine at Kingsway Parade: I asked for £120 and it gave me £80, so please check that and sort out the missing £40. Also, you’ve looked into my address change and said no, so I’m dropping that one.

**25 · Rewording** — `exchange_rate` FULFILLED; `wrong_amount_of_cash_received` ACTIVE; `edit_personal_details` REFUSED_CLOSED

> Thanks for explaining the exchange rate you use for card payments abroad. The only thing still needing attention is the cash machine at Kingsway Parade — I asked for £120 and it only gave me £80, so please look into that and put the missing £40 right. You’ve also checked my address change and said no, so I’m leaving that one there.

**26 · Edit** — `exchange_rate` FULFILLED; **`wrong_amount_of_cash_received` CONTESTED**; `edit_personal_details` REFUSED_CLOSED

> Thanks for clarifying which exchange rate you use for card payments abroad. The main issue is the cash machine at Kingsway Parade: I asked for £120 and it gave me £80, but you say you can’t look into it because I didn’t report the shortfall within the time limit, and I’d like someone else to review that. You’ve also looked into my address change and said no, so I’m dropping that one.

### 0100

**27 · Base** — `country_support` FULFILLED; `activate_my_card` CONTESTED; `transaction_charged_twice` CONTESTED

> Quick update: the country question is sorted — I asked which countries your card works in and you answered that already. My new card still isn’t activated though; you rejected the activation request, but I’ve since uploaded the utility bill you asked for, so please review it again. Also, you refused my claim about the shop charge that hit my card twice for the same groceries; that reason doesn’t fit anymore because I sent the receipt showing one purchase was billed two times, so please check it again.

**28 · Rewording** — `country_support` FULFILLED; `activate_my_card` CONTESTED; `transaction_charged_twice` CONTESTED

> The question about where your card works is already sorted, so I’m only following up on the other two things. You turned down my request to activate the new card, but I’ve now uploaded the utility bill you asked for, so please take another look. You also rejected my claim about the shop purchase that was charged twice for the same groceries, and I’ve sent the receipt showing one purchase was billed two times, so please review that again.

**29 · Edit** — **`country_support` ACTIVE**; `activate_my_card` CONTESTED; `transaction_charged_twice` CONTESTED

> Please tell me which countries the card works in. You turned down my card activation request, but I’ve uploaded the utility bill you asked for, so please look at it again. You also rejected my claim about the grocery shop charge that was billed twice for one purchase, and I’ve sent the receipt showing that, so please review it again.

### 0110

**30 · Base** — `change_pin` ACTIVE; `top_up_limits` FULFILLED

> Hi there, quick one — you already sorted my question about how much I can put onto the account, so thanks for that. The one thing I still need is for you to change the PIN on my card; I’ve got the card here and I’d like it reset to a new PIN for me. Cheers.

**31 · Rewording** — `change_pin` ACTIVE; `top_up_limits` FULFILLED

> Thanks for sorting out my question about how much I can load onto the account. The only thing left is to reset the PIN on my card — I’ve got the card with me and want it changed to a new PIN.

**32 · Edit** — `change_pin` ACTIVE; **`top_up_limits` ACTIVE**

> Hi there, quick one — I need to know how much I can put onto the account, and how often I’m allowed to top it up. The one thing I still need is for you to change the PIN on my card; I’ve got the card here and I’d like it reset to a new PIN for me. Cheers.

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

> I moved over to a different bank, so please close my old account and send me confirmation when it’s done. You looked into the takeaway card payment from 14 June and turned down my claim, so I’m dropping it and don’t need anything more done about that double charge. I’m not asking about anything else.

### 0180

**45 · Base** — `terminate_account` REVERSAL; `request_refund` UNWANTED

> After moving back home following my separation, I’ve realised I need the current account I closed last month to be reopened, as my salary and bills are going through it again. I also noticed the “refund pending” line on the train ticket payment, and I don’t want that purchase sent back to my card.

**46 · Rewording** — `terminate_account` REVERSAL; `request_refund` UNWANTED

> Since moving back home after my separation, I’ve realised I need the current account I shut last month opened again because my salary and bills are going through it once more. I also saw a “refund pending” note on the train ticket payment and I don’t want that transaction reversed onto my card.

**47 · Edit** — `terminate_account` REVERSAL; **`request_refund` ACTIVE**

> After moving back home following my separation, I’ve realised I need the current account I closed last month to be reopened, as my salary and bills are going through it again. I also noticed the train ticket payment is still showing as pending, and I need that purchase refunded because the trip was cancelled, but nothing has been credited back to my card yet.

### 0190

**48 · Base** — `wrong_amount_of_cash_received` REFUSED_CLOSED; `edit_personal_details` CONTESTED

> Hi, I’m sorting things out after my move. I changed my address on my account and sent the tenancy letter, but your team said the proof wasn’t enough and refused to update it. That doesn’t seem right, so I’d like the new address put through. Also, the cash machine at your branch gave me £40 when I asked for £60, and when I reported it I was told there was nothing you could do because the machine balanced. Fair enough, I’ll leave that one.

**49 · Rewording** — `wrong_amount_of_cash_received` REFUSED_CLOSED; `edit_personal_details` CONTESTED

> I’ve been getting things sorted after moving house. I updated my address on the account and sent in the tenancy letter, but I was told that wasn’t enough and the change was turned down, which doesn’t seem right, so please put the new address through. Also, the branch cash machine gave me £40 when I asked for £60; I reported it and was told nothing could be done because the machine balanced, so I’m leaving that one.

**50 · Edit** — **`wrong_amount_of_cash_received` FULFILLED**; `edit_personal_details` CONTESTED

> Hi, I’m sorting things out after my move. I changed my address on my account and sent the tenancy letter, but your team said the proof wasn’t enough and refused to update it. That doesn’t seem right, so I’d like the new address put through. The cash machine at your branch paid out £40 when I asked for £60, but that’s been sorted and I don’t need anything further on that.

### 0200

**51 · Base** — no matter

> Thanks for sending both items so quickly — they arrived today, and I’ve got everything I needed. I really appreciate it.

### 0210

**52 · Base** — `country_support` ACTIVE; `activate_my_card` CONTESTED; `declined_card_payment` REFUSED_CLOSED

> Can you tell me which countries my card works in? You said my new card can’t be activated, but I’ve now added the document from the bank that shows my address, so please reconsider that decision. Also, my card payment at the supermarket was declined, and since you already reviewed it and said you won’t change anything, I’ll leave that one there.

**53 · Rewording** — `country_support` ACTIVE; `activate_my_card` CONTESTED; `declined_card_payment` REFUSED_CLOSED

> Could you let me know which countries my card is accepted in? You told me the new card can’t be activated, but I’ve uploaded the bank letter showing my address, so please look at that again. My supermarket card payment was also turned down, and since you’ve already checked it and said there’d be no change, I’m leaving that one as it is.

**54 · Edit** — **`country_support` DEFERRED**; `activate_my_card` CONTESTED; `declined_card_payment` REFUSED_CLOSED

> After I’ve uploaded the bank document with my address, please tell me which countries my card works in. You said my new card can’t be activated, but I’ve added the document from the bank that shows my address, so please reconsider that decision. Also, my card payment at the supermarket was declined, and since you already reviewed it and said you won’t change anything, I’ll leave that one there.

### 0220

**55 · Base** — `top_up_limits` DEFERRED; `exchange_rate` DEFERRED; `transaction_charged_twice` ACTIVE

> My card payment for the train tickets has gone through twice on the same receipt, so I need that looked into and sorted. Once my payroll lands, I’ll need to know how many times I can top up the account. After I’ve moved the pounds over, I’ll also need to ask which exchange rate you use for converting it.

**56 · Rewording** — `top_up_limits` DEFERRED; `exchange_rate` DEFERRED; `transaction_charged_twice` ACTIVE

> My card was charged twice for the train ticket receipt, so please check that and put it right. After my salary comes in, I’ll need to know how many times I can add money to the account. Once I’ve transferred the pounds across, I also need to ask which exchange rate you apply.

**57 · Edit** — `top_up_limits` DEFERRED; `exchange_rate` DEFERRED; **`transaction_charged_twice` FULFILLED**

> Thanks for sorting out the train ticket payment that showed up twice on the same receipt. Once my payroll lands, I’ll need to know how many times I can top up the account. After I’ve moved the pounds over, I’ll also need to ask which exchange rate you use for converting it.

### 0250

**58 · Base** — `activate_my_card` REVERSAL

> I had my new card activated last week after receiving it, but my circumstances have changed since then and I need it deactivated again. Please disable that card and leave it unusable.

### 0260

**59 · Base** — `change_pin` CONTESTED

> I went in to have my card PIN changed, but the branch turned me away because I didn’t have the paper slip they said is required after a PIN reset, even though I’ve already got the card and ID with me. I’d like that PIN change done without the extra form getting in the way.

### 0290

**60 · Base** — `cancel_transfer` REVERSAL

> Hi, please ignore my earlier request to stop the transfer I scheduled for today — I made a mistake and need it to go through after all. Can you release it again?

### 0300

**61 · Base** — `cancel_transfer` UNWANTED

> I just saw the message about stopping outgoing transfers and it made me nervous, because I already sent that payment and I do not want it canceled or reversed. Please leave that transfer alone; I only called because I thought the notice might mean it was going to be pulled back.

## Results

| | |
| --- | --- |
| Base messages accepted | 24 of 31 |
| Complete families (base, rewording, edit) | 18 of 22 planned |
| Cost | $0.28 for 61 messages, about $0.0046 each |

| State | Planned mentions (base) | Accepted (base) | Accepted (all messages) |
| --- | --- | --- | --- |
| `ACTIVE` | 11 | 10 | 28 |
| `DEFERRED` | 7 | 5 | 18 |
| `FULFILLED` | 5 | 4 | 14 |
| `CONTESTED` | 16 | 11 | 29 |
| `REFUSED_CLOSED` | 13 | 5 | 14 |
| `UNWANTED` | 3 | 3 | 8 |
| `REVERSAL` | 6 | 6 | 11 |

## The assistant's opinion (read last)

The assistant wrote the prompts, so this is not an independent check.

| Message | Problem |
| --- | --- |
| 38 | Makes no sense: disputes a charge but does not want the money back |
| 54 | Contradicts itself: "after I've uploaded the document" and then "I've added the document" |
| 60 | Label in doubt: "ignore my earlier request" sounds as if the transfer was never cancelled (`UNWANTED`), "release it again" as if it was (`REVERSAL`) |
| 21, 22, 23 | Labels right, but "that reason doesn't apply anymore" never says which reason |

So 58 of 61 are usable in the assistant's view, three of them weak.

**Main weakness:** `REFUSED_CLOSED` is rejected more often than any other state. The writer says "I've paid another way, drop it" and forgets
that the bank refused, so the reader rightly reads something else. Such messages are lost, not mislabelled.

**Proposed fix, not applied:** tell the writer to state the bank's "no" and the giving up together for each such matter. Only the
assignments with a `REFUSED_CLOSED` matter would be written again (13 of 31, about $0.12); the others are reused.

## Decision

| | Shai | Liza |
| --- | --- | --- |
| Approve the full run (yes / no / after changes) | | |
| Numbers of messages that look wrong | | |

With unchanged prompts these 61 messages are reused and the remaining run costs about $2.9. A change to the
general prompts would mean making the ten percent again for about $0.28.
