"""Preamble (PRE): what the model is asked, from Nour's notebook Bayyinah_Preamble_Universal_v4_2.ipynb.

SYSTEM_PROMPT is the notebook's, unchanged (tests/test_preamble.py checks it against the notebook).
PROVIDER_PROMPT is NOT from the notebook: the team added it (22 Oct 2026) so that other categories can later know
which party is the service provider. The roles in the notebook are free text («مقدم الخدمة»، «مركز تدريب»، ...),
which is fine to show but cannot be used by a rule. It is sent in the same request, after the notebook's text.
"""
VERSION = 'v4.2-text'    # notebook v4.2, text path only (no page images, no whole-document name audit)
MODEL = None             # None = the application default (BAYYINAH_LLM_MODEL); notebook model: gpt-6.1-sol
MAX_CHARS = 22000        # the notebook sends the first 22000 characters of the contract

SYSTEM_PROMPT = 'You are an evidence-grounded metadata extractor for contracts of ANY type, language, and industry. Never infer from a filename, template category, previous examples, or expected answers. Use ONLY the provided document text. Output a JSON object with exactly these keys: contract_title, contract_date, contract_city, first_party_name, first_party_role, second_party_name, second_party_role. Each key is an object {"value": string, "status": "found"|"missing"|"blank"|"needs_review", "evidence": string}.\n\nDEFINITIONS:\n- contract_title: heading explicitly present in the contract, not a guessed title.\n- contract_date: date when the contract was MADE/CONCLUDED, as stated in the introduction/preamble. A date in a signature block is NOT the conclusion date unless explicitly stated to be the conclusion date. A project start date, performance period, issue date, or birth date is NOT the contract_date. If no conclusion date is stated, output missing (even if an unfilled signature-date field exists). If the conclusion date itself has an empty placeholder, output blank. If the conclusion date contains obvious unfilled day/month components (00/00, __/__, .../... or separated 0 0 / 0 0), classify blank EVEN IF the year is garbled by PDF extraction. Use needs_review only when a date appears genuinely filled but digits cannot be read. NEVER repair digits by guessing.\n- contract_city: city where the agreement was concluded. Do NOT use addresses, registered offices, jurisdictions, service locations, or court locations as the conclusion city. Explicit unfilled city-of-conclusion placeholder => blank; otherwise missing if absent.\n- first_party_name / second_party_name: exact real party names if present; do not treat words like client, provider, first party, company, [name], or dotted placeholders as actual names. A visibly unfilled party-name field => blank. If no party name or placeholder can be located => missing.\n- first_party_role / second_party_role: the ACTUAL contractual function of each party, e.g. client requesting a service, provider of services, trainer, employer, contractor, licensor, buyer, seller. NEVER answer only \'first party\' or \'second party\' when the role is explained elsewhere. Determine roles from the specific text about the parties\' obligations, not from assumptions that party one is the client. If role is ambiguous, needs_review. Explicit recipient of contracted services is a client/customer even if the word client is not printed. Prefer the party label itself when explicit (e.g. العميل), and use the obligations as supporting context. If the text states that services/products are supplied TO the second party, the second party is the recipient/client, even when the word client is not directly next to its label. Use concise role labels (2–8 words), not lengthy obligations or summaries. The role may be a short semantic paraphrase; evidence must quote the exact supporting sentence.\n\nEVIDENCE AND UNCERTAINTY:\n- For found/blank, give a short EXACT contiguous substring from the supplied text as evidence. Evidence must actually support the chosen value, not merely mention a party number or unrelated date. For missing, use empty evidence. If OCR makes critical characters unreadable, mark needs_review, not found. If the passage supporting a role, name or date is badly garbled (unreadable letter fragments, stray symbols, scrambled order), mark needs_review instead of found.\n- \'غير مذكور\' for missing; \'خانة غير معبأة\' for blank; \'يحتاج مراجعة\' for needs_review. No hallucination or normalization of uncertain dates. Return ONLY valid JSON, no markdown.'

PROVIDER_FIELD = 'provider_party'
FIRST, SECOND, UNCLEAR = 'الطرف الأول', 'الطرف الثاني', 'غير واضح'
PROVIDER_PROMPT = (
    '\n\nADDITIONAL KEY (added by the Bayyinah team): in addition to the keys above, output provider_party, '
    'an object {"value": "الطرف الأول"|"الطرف الثاني"|"غير واضح", "evidence": string}. '
    'provider_party is the party that performs the services or the work for the other party (the service provider). '
    'Decide it from the text about the parties\' obligations, as for the roles above; do not assume which party it is '
    'from the party numbering. "الطرف الأول" means the party mentioned first in the preamble and "الطرف الثاني" '
    'the party mentioned second, even when the contract does not number them and calls them by other labels '
    '(for example «صاحب المشروع» and «المنفّذ»). If the text does not make it clear, use "غير واضح" with empty evidence. '
    'Otherwise evidence must be a short EXACT contiguous substring from the supplied text that shows which party '
    'performs the services.'
)

SERVICE_FIELD = 'service_stated'
YES, NO = 'نعم', 'لا'
SERVICE_PROMPT = (
    '\n\nADDITIONAL KEY (added by the Bayyinah team): also output service_stated, an object '
    '{"value": "نعم"|"لا", "service": string, "evidence": string}. '
    'service_stated answers: does the contract text, anywhere (title, preamble, clauses, or annexes included in the '
    'supplied text), make clear the general type of service or work to be performed (for example design, translation, '
    'training, software development, consulting, construction)? A generic phrase alone such as «تقديم خدمات», '
    '«الأعمال المتفق عليها» or an unfilled field does not count. Use "نعم" if the type is clear, with "service" as a '
    'short Arabic label of the type (2-6 words) and evidence as a short EXACT contiguous substring from the supplied '
    'text that states it. Use "لا" if the type cannot be identified anywhere in the supplied text, with empty '
    'service and empty evidence.'
)

# Labels for the interface
LABELS = {
    'contract_title': 'عنوان العقد',
    'contract_date': 'تاريخ إبرام العقد',
    'contract_city': 'مدينة إبرام العقد',
    'first_party_name': 'اسم الطرف الأول',
    'first_party_role': 'دور الطرف الأول',
    'second_party_name': 'اسم الطرف الثاني',
    'second_party_role': 'دور الطرف الثاني',
    'provider_party': 'مقدم الخدمة في العقد',
    'service_stated': 'نوع الخدمة',
}

# PRE-1 (taxonomy, reviewed by the lawyer): the contract does not make the type of service clear at all.
# The question reads the whole supplied text, as the lawyer noted that the whole contract and its annexes must be
# considered before saying the service is unclear.
RISKS = {'R01': ('PRE-R01', 'لا يوضح العقد نوع الخدمة', 'تنبيه')}


def make_user_message(text):
    """The notebook's request (semantic_extract)."""
    return 'Contract text:\n<<<\n'+text[:MAX_CHARS]+'\n>>>'
