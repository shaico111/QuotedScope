# 13 · The first ten percent of run2, to read

For **Shai and Liza**. 31 of the 305 train assignments were tried; 74 messages were accepted and are listed here. The rest of run2 is
**not** generated until both of you approve.

**How to read.** For each message ask: could a customer have written this, and are the labels right? Meanings of the states:
[guide](../annotation_guide_v2.md). `Rewording` must keep the meaning of the base; `Edit` must change only the matter in **bold**.
Note the number of any message that looks wrong. About 30 to 40 minutes. Read the messages before the last section, which has the
assistant's opinion.

## Messages

### 0000

**1 · Base** — `change_pin` CONTESTED; `activate_my_card` CONTESTED

> I’ve just moved and received my new debit card, but you said you can’t activate it because I missed the 30-day deadline. Would you change that answer? I also asked to set a new PIN and was told it can’t be changed, and I want to appeal that refusal and have the PIN changed.

**2 · Rewording** — `change_pin` CONTESTED; `activate_my_card` CONTESTED

> I’ve recently moved and received my replacement debit card, but I was told it can’t be activated because the 30-day deadline has passed. I don’t accept that answer. I also asked for a new PIN and was told the PIN can’t be changed, so please change it anyway.

**3 · Edit · new** — **`change_pin` ACTIVE**; `activate_my_card` CONTESTED

> I’ve just moved and received my new debit card, but you said you can’t activate it because I missed the 30-day deadline. Would you change that answer? I also need the PIN on the card changed because I set it wrong when I got the card, and it hasn’t been changed yet.

### 0010

**4 · Base** — `terminate_account` REFUSED_CLOSED; `wrong_amount_of_cash_received` CONTESTED; `declined_card_payment` REFUSED_CLOSED

> On my trip last weekend, the cash machine gave me £40 when I asked for £60, and you said no because I was past the 2-day window, but I only got back yesterday so please put that right. My card payment for the train ticket got declined, and you said no because I sent the receipt late, but I've sorted it another way and I've made my peace with that. I also asked to close my savings account and you said it can't be done; I've stopped asking for it.

**5 · Rewording** — `terminate_account` REFUSED_CLOSED; `wrong_amount_of_cash_received` CONTESTED; `declined_card_payment` REFUSED_CLOSED

> Last weekend the cash machine gave me £40 when I asked for £60, and you said no because I was outside the 2-day limit, but I only got back yesterday please sort that out. My train ticket card payment was declined, and you refused because I sent the receipt too late; I've dealt with it another way and I've stopped asking for it. I also asked to close my savings account and was told it can't be done, so there's no need to look at that again.

**6 · Edit** — **`terminate_account` FULFILLED**; `wrong_amount_of_cash_received` CONTESTED; `declined_card_payment` REFUSED_CLOSED

> On my trip last weekend, the cash machine gave me £40 when I asked for £60, and you said no because I was past the 2-day window, but I only got back yesterday so please put that right. My card payment for the train ticket got declined, and you said no because I sent the receipt late, but I've sorted it another way and I've made my peace with that. I also asked to close my savings account and you’ve done that, so I don’t need anything more on it.

### 0020

**7 · Base** — `declined_card_payment` DEFERRED; `edit_personal_details` REVERSAL

> Hi, I’m hoping you can help. My card payment for some concert tickets was declined, and once the venue has confirmed the booking from their side, I’d like that looked into. I also noticed my home address was updated to the wrong one, and I’m not happy with how it’s turned out — could it be reversed back to the earlier address?

**8 · Rewording** — `declined_card_payment` DEFERRED; `edit_personal_details` REVERSAL

> Hello, I need help with two things. My card payment for concert tickets didn’t go through, and once the venue confirms the booking, I’d like you to check it. Also, my home address has been set to the wrong one, and I want it put back to the earlier address.

**9 · Edit · new** — `declined_card_payment` DEFERRED; **`edit_personal_details` UNWANTED**

> Hi, I’m hoping you can help. My card payment for some concert tickets was declined, and once the venue has confirmed the booking from their side, I’d like that looked into. Please don’t change my home address as part of this, because the booking needs to stay matched to the address already on my account.

### 0030

**10 · Base** — `transaction_charged_twice` CONTESTED; `exchange_rate` FULFILLED

> I’m writing to object to your refusal on the card payment that was charged twice; one purchase went through two times, and I want to appeal that decision. Your explanation of which exchange rate you use lets me work out the cost before I buy in euros.

**11 · Rewording** — `transaction_charged_twice` CONTESTED; `exchange_rate` FULFILLED

> You turned down my claim about a card payment that went through twice, so please put that right. Also, the exchange-rate note you sent shows the rate you use, which lets me work out the euro cost before I buy.

**12 · Edit** — `transaction_charged_twice` CONTESTED; **`exchange_rate` ACTIVE**

> I’m writing to object to your refusal on the card payment that was charged twice; one purchase went through two times, and I want to appeal that decision. Could you tell me which exchange rate you use when I pay in euros so I can check the amount before I buy?

### 0040

**13 · Base** — `cancel_transfer` ACTIVE

> I was just looking at my account and saw the wire I sent this morning for the rent deposit hasn’t gone through yet. Please stop that transfer before it leaves my account; I sent it to the wrong landlord by mistake.

**14 · Rewording** — `cancel_transfer` ACTIVE

> I checked my account and the wire I submitted this morning for the rent deposit is still pending. Please cancel it before it goes out, because I entered the wrong landlord by mistake.

**15 · Edit · new** — **`cancel_transfer` UNWANTED**

> I sent a wire this morning for the rent deposit to what I thought was the wrong landlord, but I’ve checked and it’s actually the right account after all. I was going to have the transfer stopped, but please let it go through.

### 0050

**16 · Base · new** — `country_support` DEFERRED; `activate_my_card` REVERSAL; `wrong_amount_of_cash_received` REFUSED_CLOSED

> I’ll come back later with a question about which countries the card works in as soon as I’ve sorted the rest of my trip. My new card was activated, but I want it put back inactive because I’m unhappy with that. The ATM gave me €60 instead of the €100 I asked for, and your team said no because I didn’t have the receipt, so it isn’t worth arguing about.

**17 · Rewording · new** — `country_support` DEFERRED; `activate_my_card` REVERSAL; `wrong_amount_of_cash_received` REFUSED_CLOSED

> I’ll come back later about which countries the card works in once I’ve sorted the rest of my trip. My new card has been activated, but I want that put back to inactive because I’m unhappy with it. The cash machine gave me €60 when I asked for €100, and your team said no because I didn’t have the receipt, so I can live with that.

**18 · Edit · new** — `country_support` DEFERRED; **`activate_my_card` FULFILLED**; `wrong_amount_of_cash_received` REFUSED_CLOSED

> I’ll come back later with a question about which countries the card works in as soon as I’ve sorted the rest of my trip. Great, my new card is activated and everything looks fine. The ATM gave me €60 instead of the €100 I asked for, and your team said no because I didn’t have the receipt, so it isn’t worth arguing about.

### 0060

**19 · Base** — `change_pin` ACTIVE

> I sent in the form to change my card PIN last week, but the code on the card has not been updated yet. I’d like the bank to set a new PIN for it before I use it abroad next month.

**20 · Rewording** — `change_pin` ACTIVE

> I posted the PIN change form last week, but the PIN on my card hasn’t been updated yet. Please issue a new PIN before I use the card overseas next month.

**21 · Edit** — **`change_pin` DEFERRED**

> I sent in the form to change my card PIN last week, but the code on the card has not been updated yet. Please set a new PIN later, once I’m back from my trip abroad next month.

### 0070

**22 · Base** — `change_pin` REFUSED_CLOSED; `declined_card_payment` CONTESTED

> I tried paying with my card and it didn’t go through, and when I asked about it you said there was nothing you could do. I’ve got the merchant receipt now, so would you change your answer on that? Also, I asked about changing my PIN and was told that couldn’t be done; I’ve found another way, and I’ve made my peace with that.

**23 · Rewording** — `change_pin` REFUSED_CLOSED; `declined_card_payment` CONTESTED

> My card payment was declined, and when I asked about it, I was told there was nothing you could do. I’ve got the merchant receipt, and I don’t accept that answer. I also asked to change my PIN and was told it couldn’t be done, so I’ve stopped asking for that.

**24 · Edit** — **`change_pin` FULFILLED**; `declined_card_payment` CONTESTED

> I tried paying with my card and it didn’t go through, and when I asked about it you said there was nothing you could do. I’ve got the merchant receipt now, so would you change your answer on that? My new PIN works, so thanks for changing it for me.

### 0080

**25 · Base · new** — `activate_my_card` REVERSAL; `cancel_transfer` CONTESTED

> I need the card you activated yesterday made inactive again; my situation has changed. You said you couldn’t cancel the wire this morning because the landlord payment had already gone out, but the lease was canceled this afternoon, so I insist on stopping it.

**26 · Rewording · new** — `activate_my_card` REVERSAL; `cancel_transfer` CONTESTED

> Please undo the card activation you set up yesterday and make it inactive again; my situation has changed. This morning I was told the wire could not be canceled because the landlord payment had already gone out, but the lease was canceled this afternoon, so I want to appeal that refusal and stop the transfer.

**27 · Edit · new** — **`activate_my_card` FULFILLED**; `cancel_transfer` CONTESTED

> My new card is active and works in the app. You said you couldn’t cancel the wire this morning because the landlord payment had already gone out, but the lease was canceled this afternoon, so I insist on stopping it.

### 0090

**28 · Base** — `exchange_rate` FULFILLED; `wrong_amount_of_cash_received` ACTIVE; `edit_personal_details` REFUSED_CLOSED

> You replied yesterday about which exchange rate you use for card payments in Spain, so that's clear. The cash machine at King Street gave me £40 when I asked for £60, so please look into that. I also asked to change my address, but you said no, so I'll leave that.

**29 · Rewording** — `exchange_rate` FULFILLED; `wrong_amount_of_cash_received` ACTIVE; `edit_personal_details` REFUSED_CLOSED

> Great, your reply yesterday about which exchange rate you use for card payments in Spain cleared that up. The cash machine on King Street gave me £40 when I asked for £60, so please look into that. You also said no when I asked to change my address, and it isn’t worth arguing about.

**30 · Edit** — `exchange_rate` FULFILLED; **`wrong_amount_of_cash_received` CONTESTED**; `edit_personal_details` REFUSED_CLOSED

> You replied yesterday about which exchange rate you use for card payments in Spain, so that's clear. The cash machine at King Street paid out £40 when I asked for £60, and you refused to put that right because I’d missed the deadline to query it, but I want to appeal that. I also asked to change my address, but you said no, so I'll leave that.

### 0100

**31 · Base** — `country_support` FULFILLED; `activate_my_card` CONTESTED; `transaction_charged_twice` CONTESTED

> Your answer about which countries my card works in was helpful. You refused to activate my new card, but I’ve now uploaded the ID you asked for, so please get it activated. I also want to appeal the refusal on the double charge for one hotel booking; you said it was only a pending hold, but the booking receipt shows it was charged twice, so please file an objection.

**32 · Rewording** — `country_support` FULFILLED; `activate_my_card` CONTESTED; `transaction_charged_twice` CONTESTED

> Your answer about which countries my card works in is clear now. You said no to activating my new card, but I’ve uploaded the ID you asked for, so could you change that decision and activate it? You said the hotel booking was only a pending hold and wouldn’t be corrected, but the receipt shows the same booking was paid twice, so please deal with it.

**33 · Edit** — **`country_support` ACTIVE**; `activate_my_card` CONTESTED; `transaction_charged_twice` CONTESTED

> Can you tell me which countries my card works in? You refused to activate my new card, but I’ve now uploaded the ID you asked for, so please get it activated. I also want to appeal the refusal on the double charge for one hotel booking; you said it was only a pending hold, but the booking receipt shows it was charged twice, so please file an objection.

### 0110

**34 · Base** — `change_pin` ACTIVE; `top_up_limits` FULFILLED

> Hi there — I’ve got the answer on how much or how often I can top up, so that part’s clear. Could you please change my card PIN for me? I haven’t had that done yet, and I’d like to get it sorted through the bank rather than trying anything myself.

**35 · Rewording** — `change_pin` ACTIVE; `top_up_limits` FULFILLED

> I can see you’ve already answered my question about how much I can top up, and how often I can do it, so that part is fine. Could you change my card PIN for me? It hasn’t been done yet, and I’d rather have the bank do it than try to handle it myself.

**36 · Edit** — `change_pin` ACTIVE; **`top_up_limits` ACTIVE**

> Hi there — I need to know how much I can top up, or how often, before I add any more money. Could you please change my card PIN for me? I haven’t had that done yet, and I’d like to get it sorted through the bank rather than trying anything myself.

### 0120

**37 · Base** — `declined_card_payment` REFUSED_CLOSED; `transaction_charged_twice` ACTIVE; `cancel_transfer` REFUSED_CLOSED

> I was sorting the move yesterday and my card payment for the van hire was declined, but support said they can’t review it once the merchant’s window is closed, so I’ll leave it. The card payment for the boxes at the hardware shop went through twice, though, and that needs looking into. I also sent the rent transfer to the old account by mistake, and I was told it can’t be cancelled now, so I’ll leave that too.

**38 · Rewording** — `declined_card_payment` REFUSED_CLOSED; `transaction_charged_twice` ACTIVE; `cancel_transfer` REFUSED_CLOSED

> While I was sorting the move yesterday, my card payment for the van hire was declined, and support said they couldn’t look at it because the merchant’s window had closed, so I’m not going to argue about that. The boxes I bought at the hardware shop were charged twice, and I’d like that checked. I also sent the rent to the old account by mistake, and I was told it can’t be cancelled, so I’ll leave that as well.

**39 · Edit** — **`declined_card_payment` FULFILLED**; `transaction_charged_twice` ACTIVE; `cancel_transfer` REFUSED_CLOSED

> My card payment for the van hire yesterday didn’t go through, but the bank fixed it this morning, so I don’t need anything further on that. The card payment for the boxes at the hardware shop went through twice, though, and that needs looking into. I also sent the rent transfer to the old account by mistake, and I was told it can’t be cancelled now, so I’ll leave that too.

### 0130

**40 · Base** — `declined_card_payment` ACTIVE

> Hi, I just tried to pay with my card at the pharmacy this morning and it was turned down, even though there should have been enough money on it. Could you look into why that payment didn’t go through and sort it out? Thanks.

**41 · Rewording** — `declined_card_payment` ACTIVE

> Hello, I tried to use my card at the pharmacy this morning, but the payment was declined even though there should have been enough funds available. Could you please check what caused it and get it sorted out? Thanks.

**42 · Edit** — **`declined_card_payment` DEFERRED**

> After my insurance company has sorted the prescription issue, could you look into why my card payment at the pharmacy this morning was turned down? There should have been enough money on it, but it didn’t go through.

### 0140

**43 · Base** — `request_refund` ACTIVE

> Hello, I’m really frustrated that the card payment for my canceled order on July 8 still hasn’t been refunded. The seller said the order was canceled, but the charge is still on my account, so please reverse that payment and send the money back to me.

**44 · Rewording** — `request_refund` ACTIVE

> Hello, I’m disappointed that the card charge for my order from July 8 hasn’t been returned after the seller canceled it. Please reverse the payment and put the money back into my account.

**45 · Edit** — **`request_refund` UNWANTED**

> Hello, The seller is sending a replacement for the order from July 8, so please don’t reverse that card payment. I’m fine leaving the charge in place because the original item is being handled through the exchange, and I don’t need the money back.

### 0150

**46 · Base** — `top_up_limits` ACTIVE; `activate_my_card` UNWANTED; `wrong_amount_of_cash_received` DEFERRED

> I’m fed up with having to chase this. I was going to have the new card activated, but please leave it inactive, and I need to know how much or how often I can top up the account. As soon as the CCTV from the cash machine is checked, I’ll need you to look into the machine giving me less cash than I asked for.

**47 · Rewording · new** — `top_up_limits` ACTIVE; `activate_my_card` UNWANTED; `wrong_amount_of_cash_received` DEFERRED

> Please don’t activate the new card — I was going to use it but I’ve changed my mind. Also, could you tell me how much I can top up the account, or how often I’m allowed to do it? Once the CCTV from the cash machine has been checked, I’d like you to look into it paying out less cash than I asked for.

**48 · Edit · new** — `top_up_limits` ACTIVE; **`activate_my_card` ACTIVE**; `wrong_amount_of_cash_received` DEFERRED

> I’m fed up with having to chase this. Please activate the new card for me; I was expecting it to be ready by now, and I need to know how much or how often I can top up the account. As soon as the CCTV from the cash machine is checked, I’ll need you to look into the machine giving me less cash than I asked for.

### 0160

**49 · Base** — `terminate_account` ACTIVE; `transaction_charged_twice` CONTESTED

> I want you to close my account, please. I’d also like the double charge on my card for the hotel booking sorted out properly — the payment went through twice, and you’ve already said you won’t refund it, which I don’t think is right.

**50 · Rewording** — `terminate_account` ACTIVE; `transaction_charged_twice` CONTESTED

> Please close my account for me. Also, the hotel charge on my card was taken twice for the same booking, and you’ve already said you won’t refund it, which I don’t accept.

**51 · Edit** — `terminate_account` ACTIVE; **`transaction_charged_twice` REFUSED_CLOSED**

> I want you to close my account, please. The hotel booking was charged twice on my card, and after looking into it you said no to refunding it, so I’ll leave it.

### 0170

**52 · Base** — `request_refund` CONTESTED; `activate_my_card` REFUSED_CLOSED

> After I moved house, I bought a train ticket online and the service was cancelled, so I claimed back the £86. Your team refused it because I sent it after the 120-day limit, and I’d like a manager to decide. You also said no to activating my new card because the address check didn’t match, and I won’t take it any further.

**53 · Rewording · new** — `request_refund` CONTESTED; `activate_my_card` REFUSED_CLOSED

> After I changed address, I booked a train ticket online and the journey was cancelled, so I asked for the £86 back. You refused the refund because it was sent in after the 120-day limit, and I want you to put that right. You also said no to activating my new card because the address check didn’t match; fair enough, I accept that.

**54 · Edit · new** — `request_refund` CONTESTED; **`activate_my_card` CONTESTED**

> After I moved house, I bought a train ticket online and the service was cancelled, so I claimed back the £86. Your team refused it because I sent it after the 120-day limit, and I’d like a manager to decide. You refused to activate my new card because the address check didn’t match, but I expect it to be activated.

### 0180

**55 · Base** — `terminate_account` REVERSAL; `request_refund` UNWANTED

> Since I’ve started a new job, I need my closed account reopened so my pay can go in and my bills can come out of it again. I also saw the hotel email about refunds to the original card, and I’m happy for the booking charge to stay as it is because the room was used and nothing needs reversing.

**56 · Rewording** — `terminate_account` REVERSAL; `request_refund` UNWANTED

> I’ve started a new job, so could you please reopen my closed account and put it back how it was so my wages can be paid in and my bills can come out of it again? I also saw the hotel email about refunds going to the original card, but I’m fine with the booking charge staying as it is since the room was used and nothing needs reversing.

**57 · Edit** — `terminate_account` REVERSAL; **`request_refund` ACTIVE**

> Since I’ve started a new job, I need my closed account reopened so my pay can go in and my bills can come out of it again. I also want the hotel booking charge refunded to the original card, as the stay was cancelled and the payment hasn’t been returned yet.

### 0190

**58 · Base** — `wrong_amount_of_cash_received` REFUSED_CLOSED; `edit_personal_details` CONTESTED

> Hi, I’m writing in a rush after trying to update my home address on file and being told the bank won’t change it. Please get that sorted anyway. Also, when I withdrew cash from the ATM, it paid out less than I asked for and the branch said no to fixing it, so I’ve made my peace with that.

**59 · Rewording** — `wrong_amount_of_cash_received` REFUSED_CLOSED; `edit_personal_details` CONTESTED

> I tried to update my home address on file, but I was told the bank wouldn’t change it. Would you change your answer and sort that out? Also, the ATM gave me less cash than I asked for, and the branch said no to fixing it, so I’ve stopped asking for it.

**60 · Edit · new** — **`wrong_amount_of_cash_received` FULFILLED**; `edit_personal_details` CONTESTED

> Hi, I’m writing in a rush after trying to update my home address on file and being told the bank won’t change it. Please get that sorted anyway. The bank corrected the cash machine issue after it paid out £20 less than I asked for, so that part is done.

### 0200

**61 · Base** — no matter

> Thanks for sorting everything out — the letter arrived yesterday, so all good from my side.

### 0210

**62 · Base** — `country_support` ACTIVE; `activate_my_card` CONTESTED; `declined_card_payment` REFUSED_CLOSED

> You said you can’t activate my new card, but I now have the signed ID form, so please activate it. Also, which countries does this card work in? My card payment to a shop was declined, and since you said you won’t change it, I’ve stopped asking for it.

**63 · Edit** — **`country_support` DEFERRED**; `activate_my_card` CONTESTED; `declined_card_payment` REFUSED_CLOSED

> You said you can’t activate my new card, but I now have the signed ID form, so please activate it. As soon as that’s done, I’d like to know which countries this card works in. My card payment to a shop was declined, and since you said you won’t change it, I’ve stopped asking for it.

### 0220

**64 · Base** — `top_up_limits` DEFERRED; `exchange_rate` DEFERRED; `transaction_charged_twice` ACTIVE

> One card payment for lunch has gone through twice, so I need someone to look into that and sort out the extra charge. Once my transfer has cleared, I’ll need to ask how much I can top up the account and which exchange rate you use for it.

**65 · Rewording** — `top_up_limits` DEFERRED; `exchange_rate` DEFERRED; `transaction_charged_twice` ACTIVE

> A lunch card payment has been put through twice, so please check it and remove the extra charge. When my transfer has gone through, I’ll need to ask how much I can add to the account and which exchange rate you use.

**66 · Edit · new** — `top_up_limits` DEFERRED; `exchange_rate` DEFERRED; **`transaction_charged_twice` FULFILLED**

> Thanks for sorting out the lunch card payment that was charged twice. Once my transfer has cleared, I’ll need to ask how much I can top up the account and which exchange rate you use for it.

### 0230

**67 · Base** — `wrong_amount_of_cash_received` CONTESTED; `edit_personal_details` REFUSED_CLOSED; `exchange_rate` FULFILLED

> I’m sorting a few things before I move next week. Yesterday the ATM gave me €150 when I asked for €200, and you refused to put it right without the slip; I’ve got it now, so please put that right. You also said no to changing my phone number without a new ID, fair enough, I accept that. Your note on which exchange rate you use was clear, nice one.

### 0240

**68 · Base** — `edit_personal_details` CONTESTED; `terminate_account` REFUSED_CLOSED

> Hi, I moved last week and I’ve got the tenancy letter and council update for my new address, but your team told me it can’t be changed. Could a manager or colleague please decide on it? Also, when I asked to close the account, I was told no, and I’ve found another way, so I’ve stopped asking for that.

### 0250

**69 · Base** — `activate_my_card` REVERSAL

> I had the new card activated when I was sorting out a temporary payment issue, but that situation has passed and the card was already switched on. Please make it inactive again.

### 0260

**70 · Base** — `change_pin` CONTESTED

> I went in to have the card PIN changed, but the branch turned me away because my ID card had expired two days before the appointment. That seems off to me, and I want to appeal that refusal and get the PIN change done anyway, since I had everything else with me.

### 0270

**71 · Base** — `wrong_amount_of_cash_received` CONTESTED; `declined_card_payment` DEFERRED

> Hi, I’m frustrated that your team refused to put right the cash machine withdrawal when it paid out less than I asked for. Please put this right, and as soon as I’ve completed the merchant’s extra verification step, I want you to investigate the card payment that didn’t go through. Thanks.

### 0280

**72 · Base** — `transaction_charged_twice` DEFERRED; `activate_my_card` REFUSED_CLOSED

> I moved into the new flat last week and the replacement card arrived, but the branch said no to activating it because I didn't bring the signed ID form. Fair enough, I accept that, and I've sorted things another way. Also, the café charge for my lunch went through twice, so could someone look at that later on Friday?

### 0290

**73 · Base** — `cancel_transfer` REVERSAL

> Hi, please undo the cancellation I asked for on yesterday’s transfer. You already stopped it, and that was a mistake—I need that payment to go through after all.

### 0300

**74 · Base · new** — `cancel_transfer` UNWANTED

> I sent a transfer this morning, and the app is showing a cancel option on it. Please leave that payment alone—I don’t want it canceled because it’s already gone through.

## Results

| | |
| --- | --- |
| Base messages accepted | 31 of 31 |
| Complete families (base, rewording, edit) | 21 of 22 planned |
| Spent in the whole project so far | $5.81 of the $14.25 stop |

| State | Mentions in the plan (base) | Mentions in all accepted messages |
| --- | --- | --- |
| `ACTIVE` | 11 | 31 |
| `DEFERRED` | 7 | 20 |
| `FULFILLED` | 5 | 17 |
| `CONTESTED` | 16 | 39 |
| `REFUSED_CLOSED` | 13 | 28 |
| `UNWANTED` | 3 | 8 |
| `REVERSAL` | 6 | 11 |

## What the third external review changed

ChatGPT read the previous version (67 messages) and the code. Its points were checked one by one.

| Point | Verdict | What was done |
| --- | --- | --- |
| Edits also reword sentences about other matters | Right: 3 of 19 edits, and it blurs RQ2 | The code now names the sentences that must stay and rejects an edit that changes one (see the correction below) |
| A message without a stated refusal by the bank passed as `REFUSED_CLOSED` | Right | "It couldn't be activated" alone no longer counts; the bank must be the one who refused |
| Unclear whether a cancellation was already done | Right | Writer and reader: a `REVERSAL` needs a change that has happened |
| Contradictions ("the only thing I need" next to a second request, pay running through a closed account) | Right, the labels were correct | New writer rules, and the reader is told to look for them |
| A refund that is not wanted while the charge is disputed | Right | The customer must be content without the money |
| Phrases that give the state away | Right; fixed now and not after the full run, because then the data would have to be made again | Each matter gets one of eight ways to say it |

| State | Phrase | Before | Now |
| --- | --- | --- | --- |
| `CONTESTED` | "look at it again", "someone else" | 20 of 29 | 1 of 33 |
| `FULFILLED` | "sorted" | 12 of 15 | 6 of 17 |
| `FULFILLED` | "thank" | 8 of 15 | 2 of 17 |
| `DEFERRED` | "after", "once" | 12 of 13 | 9 of 17 |
| `REFUSED_CLOSED` | "leave it" | 7 of 19 | 6 of 24 |
| `REVERSAL` | "again", "back" | 9 of 9 | 10 of 11 |

`REVERSAL` keeps its cue, partly because undoing is hard to say without "again" or "back". The words also appear with other states. The EDA must
test how well a model does with such words alone. The reader was changed slightly, so its rule sentences were run again: 25 of 27 as expected.

## Shai's remarks and what was fixed

**Correction.** The earlier statement "0 of 22 edits change another sentence" was wrong. It was measured with `protected()`, the same
function that decides what must stay. That function only knew sentences that the reader had quoted, so "Please get that sorted
anyway" (messages 58 and 60) was free to change. Compared sentence by sentence, without that function, it was **1 of the 18 edits**
with two or more matters; the other 4 edits have one matter, so everything in them may change. An unquoted sentence now belongs
to the matter before it, and the same direct comparison gives **0 of 18**. Known limit: an unquoted sentence that follows the changed
matter but is about another one is not recognised.

| Message | Finding | Fix |
| --- | --- | --- |
| 53 | Label in doubt: "no to my new card" may be about issuing it | New check: the quote must name the activation |
| 60 | Label in doubt: "that's clear now" does not say that the bank solved it | New check: a solved problem needs words that say so |
| 15 | Sent to the wrong landlord and still wanted, without a reason | Remark, rewritten |
| 16, 17 | "left inactive after that result" is unclear; 17 only follows 16 | Remark on 16, family rewritten |
| 25-27 | The reason for the refusal is muddled, "must not stand" is stiff | Remark on 25, family rewritten |
| 47 | "later" hangs on the wrong part of the sentence | Remark, rewritten |
| 66 | "use that purchase without worrying" makes no sense | Remark, rewritten |
| 74 | "Already gone through" next to a cancellation note | Remark, rewritten |

A remark is stored in `scripts/qs/review_notes.json` with the exact text it is about, so it changes no other message. The general
prompts stayed as they were; one of the hints for a solved problem was replaced, because it led to "that's clear now".
16 of 74 messages are different from the previous version and are marked **new** above.

**Words per state.** Notebook 13 tests every word and word pair automatically. Findings on this small sample: "appeal" appears in 6 of 15
`CONTESTED` families and "stopped asking" in 5 of 12 `REFUSED_CLOSED` families, and with no other state. Both come from our own
hints. "Said no" appears in 8 of 12 `REFUSED_CLOSED` families, with 80% precision; our instruction uses the same words.

**Hints asked and hints found.** In this sample the writer follows the hints almost literally: for 12 of 13 hints checked the share in the
text equals the share in the plan, and no hint appeared unasked. The share in the plan is still no promise, so the full data is
measured too.

**Words only (TF-IDF + logistic regression, folds split by family, 154 matters, mean of 3 seeds).** The bar for our models:

| Input | Accuracy | Macro-F1 | Edit pairs with both sides right |
| --- | --- | --- | --- |
| Most frequent state | 0.21 | 0.06 | 0 of 22 |
| Topic only | 0.15 | 0.16 | 0 of 22 |
| Whole message + topic | 0.28 | 0.23 | 0.7 of 22 |
| Only the sentences about the matter | 0.61 | 0.51 | 5.3 of 22 |

The numbers are from a very small sample and will change. A high score alone does not prove a shortcut, because states are said in
words; what counts is the distance between our models and this bar on the same dev messages.

**Before any training on the full data:** (1) notebook 13 again, (2) a decision for every phrase with recall and precision of at least
0.5: keep it because the meaning needs it, or write those messages again, (3) this baseline trained on the full train part and scored
on dev with the same scorer as our models.

## The assistant's opinion (read last)

The assistant wrote the prompts, so this is not an independent check. After the fixes it sees no wrong label. Message 74 is still a little
odd (a cancel option on a transfer that has already gone through), but its label is clear.

## Decision

| | Shai | Liza |
| --- | --- | --- |
| Approve the full run (yes / no / after changes) | | |
| Numbers of messages that look wrong | | |

With unchanged prompts these messages are reused and the remaining run costs about $3.
