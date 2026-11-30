# Cross-clause risks

Some risks appear only when two clauses of different categories are read together. These rules run once per contract, after the category extraction, on the answers the categories already extracted: no extra model request, and nothing is matched against fixed sentences. They therefore apply to any contract the categories can read, and their quality follows the quality of the category answers.

## Risks between clauses (`risks.py`)

The conditions are those approved in the legal review (sheet «4- بين البنود»). Each found risk is shown on the card of its category, with the quotes of the answers that made it fire; if one of those quotes is not found in its clause, the risk is marked *needs review*.

| ID | Risk | Level | Fires when | Shown on |
|---|---|---|---|---|
| X-1 | Ownership passes before the provider receives the full fee | خطر | IP: the outputs belong to the client and the transfer is not tied to full payment (as IP-R1) — and PAY: an installment is due after delivery or the client's approval | IP |
| X-2 | The client may terminate without cause without guaranteed pay for the work done | خطر | END: the client (the party that is not the service provider, from the preamble) or both parties may terminate without cause — and END: pay for the work done is not paid or not stated | END |
| X-3 | The client may change the scope or request extra work with no price for it | خطر | CHG: the contract is amended by one party, or SCOPE: an open-ended phrase lets the client extend the scope — and CHG does not make extra work paid — and PAY gives no price for extra services (a PAY price quoted from the same clause in which CHG makes extra work free, such as «ضمن المقابل المالي المحدد», is the original fee and not a price) | CHG (SCOPE when CHG has no clause) |
| X-4 | A delay penalty without an extension when the client is late | خطر | LIAB: a penalty whose quote is about delay and not about payment — and TIME: a set completion date or period — and neither TIME nor CLIENT extends the deadlines when the client is late | TIME |
| X-5 | Conflict between the dispute-resolution method and the competent forum | تنبيه | DISP names arbitration and LAW names courts, or the reverse, in two different clauses, and neither leaves the choice open (that case is DISP-R03 / LAW-R03) | DISP |

A category that has no clause in the contract counts as «not stated» for the absence parts of a rule (for example, no CLIENT clause means no extension when the client is late). A category whose extraction failed is unknown, and a rule that needs it does not fire.

When a cross-clause risk is found, the single-category risk it extends is not shown twice (`COVERED_BY` in `app/backend/findings.py`): IP-R1 is covered by X-1 and TIME-R02 by X-4.

### Known limits

- X-2 needs the service provider from the preamble; when it is not identified, only «كلا الطرفين» is known to include the client.
- X-3: CHG answers that the contract is amended by one party without saying which party.
- X-4: LIAB answers whether a penalty exists, not whom it binds; the rule reads the penalty's quote to keep only a delay penalty that is not about late payment.
- Each category reads only its own clauses, so an answer such as «pay for the work done is not stated» may be stated in a clause classified under another category.

## Party roles from the preamble (`roles.py`)

Clauses often name the parties by their position («الطرف الأول», «الطرف الثاني») and not by their role. A category reads only its own clauses, so it cannot tell which party is the client. The preamble identifies the service provider, and this step runs first, before the cross-clause risks and the settled risks:

| Answer | Read as | When |
|---|---|---|
| IP `ip_owner` = «غير واضح» | «العميل» | its quote is found in its clause and names only one party, and that party is not the service provider |
| IP `ip_owner` = «الطرف الثاني (دوره غير محسوم من البند)» | «العميل» | the service provider is «الطرف الأول» |

The IP risks are then applied again on the new answer (the same rules), so IP-R1, IP-R2 and X-1 see the client as the owner. The changed answer records the preamble's roles under `settled_by`. Nothing changes when the preamble did not identify the service provider, or when the quote names both parties or none (for example a quote that also says what the other party may not do); the answer then stays «غير واضح».

## Absence risks settled by another category (`resolve.py`)

A category answers «not stated» when its own clauses do not state something. When another category's answer states it, with a quote found in the contract, the risk is withdrawn and recorded under `resolved` in the analysis, with the answer that settles it.

| Risk | Settled by |
|---|---|
| PAY-R3 payment after approval with no response period | CLIENT `client_approval` = «مهلة محددة» |
| TIME-R02 no extension when the client is late | CLIENT `client_delay` = «تمديد أو تعديل المواعيد صراحة» |
| DISP-R01 no binding forum after amicable settlement | LAW `forum` names courts or arbitration, with no open options |
| LAW-R03 no competent forum (when LAW names none) | DISP `dispute_forum` = «القضاء» or «التحكيم», with `forum_selection` = «محسوم» |
| TIME-R01 no completion date | a SCOPE or TIME clause says the service is provided on request, and TIME found no single or staged delivery |

## Tests

`tests/test_cross_clause.py` checks each rule on the legal review's example wording and on near misses, the party roles from the preamble, the absent and failed category cases, the settled risks, and the result shown to the user.
