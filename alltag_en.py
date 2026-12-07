"""English versions of the 30 Alltag tasks: same situations, numbers and difficulty, English wording and keys.
alltag.py takes id, area and level from the German task and prompt, checks and model answer from here."""

EN = {
    # ── easy ──
    "termin-absage": {
        "prompt": "Write a short email to Mrs Becker: our meeting on Thursday, 12 March, at 10 am has to be cancelled. "
                  "Propose Tuesday, 17 March, at 2 pm instead. Formal tone, at most 90 words. Start with a line "
                  "'Subject: …'. Output only the email.",
        "checks": [("regex", r"^\s*\**Subject:"), ("enthaelt", ["Becker"]), ("enthaelt", ["Dear"]),
                   ("enthaelt", ["17 March", "March 17", "17th March", "March 17th", "17.03", "17/03", "3/17"]),
                   ("enthaelt", ["2 pm", "2pm", "2 p.m.", "14:00", "2:00"]), ("max_woerter", 90)],
        "muster": "Subject: Rescheduling our meeting\n\nDear Mrs Becker,\n\nunfortunately our meeting on Thursday, "
                  "12 March, at 10 am has to be cancelled. May I suggest Tuesday, 17 March, at 2 pm instead? Please "
                  "let me know whether this suits you.\n\nKind regards"},
    "rechnung-auslesen": {
        "prompt": "Read the invoice and reply only with JSON with the fields invoice_number, date (YYYY-MM-DD), net, "
                  "vat, gross (numbers without currency) and payment_terms_days.\n\n"
                  "Hansen Electrical Ltd · 4 Harbour Street · Kiel\nInvoice No. RE-2026-0412\nKiel, 3 November 2026\n"
                  "Item 1 Installation of sub-distribution board, flat rate €1,250.00\nNet total €1,250.00\n"
                  "plus 19% VAT €237.50\nTotal amount €1,487.50\nPayable within 14 days without deduction.",
        "checks": [("json", "invoice_number", "RE-2026-0412"), ("json", "date", "2026-11-03"),
                   ("json", "net", 1250.0, 0.01), ("json", "vat", 237.5, 0.01), ("json", "gross", 1487.5, 0.01),
                   ("json", "payment_terms_days", 14, 0)],
        "muster": '{"invoice_number": "RE-2026-0412", "date": "2026-11-03", "net": 1250.00, "vat": 237.50, '
                  '"gross": 1487.50, "payment_terms_days": 14}'},
    "rabatt-brutto": {
        "prompt": "An offer of €2,400 net gets an 8% discount, then 19% VAT is added. What is the gross amount? "
                  "Write only 'Result: <amount>' in the last line.",
        "checks": [("zahl", "Result", 2627.52, 0.01)],
        "muster": "€2,400 − 8% = €2,208, plus 19% = €2,627.52.\nResult: 2,627.52"},
    "rezept-skalieren": {
        "prompt": "My pancake recipe for 4 people: 500 g flour, 3 eggs, 750 ml milk, 1 pinch of salt. Scale it to 6 "
                  "people, round eggs up to whole eggs. Reply only with JSON: flour_g, eggs, milk_ml.",
        "checks": [("json", "flour_g", 750, 0), ("json", "eggs", 5, 0), ("json", "milk_ml", 1125, 0)],
        "muster": '{"flour_g": 750, "eggs": 5, "milk_ml": 1125}'},
    "uebersetzen": {
        "prompt": "Translate into German, output only the translation:\n\nHi Tom, I'll arrive on Friday at around "
                  "7 pm. Can you pick me up from the station? Love, Anna",
        "checks": [("enthaelt", ["Freitag"]), ("enthaelt", ["19 Uhr", "19:00", "7 Uhr abends", "19.00"]),
                   ("enthaelt", ["Bahnhof"]), ("enthaelt", ["abholen"]),
                   ("fehlt", ["Friday", "station", "pick me up"])],
        "muster": "Hallo Tom, ich komme am Freitag gegen 19 Uhr an. Kannst du mich vom Bahnhof abholen? Liebe Grüße, "
                  "Anna"},
    "elternbrief": {
        "prompt": "Summarise the letter to parents in exactly 3 bullet points (lines starting with '- '), nothing "
                  "else:\n\nDear parents, our hiking day takes place on Thursday, 14 May. We meet at 8:00 am at the "
                  "main entrance of the school. Please give your child €5 for the entrance to the wildlife park. As "
                  "the weather is expected to be changeable, please remember rain gear and sturdy shoes. We will be "
                  "back at around 3:30 pm. Kind regards, Ms Albers",
        "checks": [("stichpunkte", 3), ("enthaelt", ["14 May", "May 14", "14th May", "May 14th"]),
                   ("enthaelt", ["8:00", "8 am", "8am", "8 a.m."]), ("enthaelt", ["€5", "5 €", "5 euro", "€ 5"]),
                   ("enthaelt", ["rain"])],
        "muster": "- Hiking day on Thursday, 14 May: meet at 8:00 am at the main entrance, back around 3:30 pm\n"
                  "- Give your child €5 for the wildlife park entrance\n- Pack rain gear and sturdy shoes"},
    "mails-sortieren": {
        "prompt": "Assign each email exactly one category: Invoice, Application, Complaint, Newsletter, Appointment, "
                  "Spam. Reply only with JSON, the key is the number, the value the category.\n\n"
                  "1: \"Please find attached my documents for the advertised office clerk position.\"\n"
                  "2: \"You have won €2,000,000! Click here to claim your prize.\"\n"
                  "3: \"Our invoice 2026-118 for €340 is due on 20 December.\"\n"
                  "4: \"The delivery arrived damaged again, that's the third time!\"\n"
                  "5: \"Does Wednesday 9 am suit you for the coordination meeting?\"\n"
                  "6: \"The December issue of our industry news: five trends for 2027.\"",
        "checks": [("json", "1", "Application"), ("json", "2", "Spam"), ("json", "3", "Invoice"),
                   ("json", "4", "Complaint"), ("json", "5", "Appointment"), ("json", "6", "Newsletter")],
        "muster": '{"1": "Application", "2": "Spam", "3": "Invoice", "4": "Complaint", "5": "Appointment", '
                  '"6": "Newsletter"}'},
    "kuendigungsfrist": {
        "prompt": "My gym contract runs until 31 December 2026. The notice period is 3 months to the end of the term. "
                  "By when must my cancellation reach the gym at the latest? Write only 'Date: YYYY-MM-DD' in the "
                  "last line.",
        "checks": [("regex", r"Date:\s*\**2026-09-30")],
        "muster": "Three months before 31 December 2026 is 30 September 2026.\nDate: 2026-09-30"},
    "korrigieren": {
        "prompt": "Correct the spelling mistakes, change nothing else, output only the corrected text:\n\n"
                  "Dear Sir or Madam, I hereby confirm reciept of your delivery of 4 May. Unfortunately the packege "
                  "with item number 2231 is missing. We would be greatful for a quick replacement, as we need the "
                  "goods untill Friday. Kind regards",
        "checks": [("enthaelt", ["receipt"]), ("enthaelt", ["package"]), ("enthaelt", ["grateful"]),
                   ("enthaelt", ["until"]), ("enthaelt", ["2231"]), ("fehlt", ["reciept", "packege", "greatful", "untill"])],
        "muster": "Dear Sir or Madam, I hereby confirm receipt of your delivery of 4 May. Unfortunately the package "
                  "with item number 2231 is missing. We would be grateful for a quick replacement, as we need the "
                  "goods until Friday. Kind regards"},
    "haushaltsbudget": {
        "prompt": "I earn €2,150 net per month. Expenses: rent €780, electricity €65, phone €20, insurance €48, food "
                  "€320. How much is left per month? Last line only 'Result: <amount>'.",
        "checks": [("zahl", "Result", 917, 0.01)],
        "muster": "Expenses total €1,233, €917 is left.\nResult: 917"},

    # ── medium ──
    "beschwerde-antwort": {
        "prompt": "Answer this customer email on behalf of the furniture store. Requirements: apologise, offer a free "
                  "replacement delivery within 5 working days, a return label for the damaged chair is enclosed, do "
                  "not blame the courier or carrier, formal tone, at most 150 words. Output only the email text.\n\n"
                  "\"My order 88213 arrived two weeks late, and the chair has a deep scratch in the backrest. I want a "
                  "replacement or my money back. – James Walker\"",
        "checks": [("enthaelt", ["Walker"]), ("enthaelt", ["88213"]), ("enthaelt", ["apolog", "sorry", "regret"]),
                   ("enthaelt", ["5 working days", "five working days", "5 business days", "five business days"]),
                   ("enthaelt", ["return label", "returns label", "return shipping label"]),
                   ("fehlt", ["courier", "carrier", "delivery company", "shipping company", "parcel service"]),
                   ("max_woerter", 150)],
        "muster": "Dear Mr Walker,\n\nwe are very sorry that your order 88213 reached you so late and damaged. We "
                  "will send you a new chair free of charge within 5 working days. A return label for the damaged "
                  "chair is enclosed.\n\nKind regards\nYour furniture store"},
    "protokoll-aufgaben": {
        "prompt": "Here are notes from the team meeting on 2 December 2026. List all tasks that are still open as a "
                  "JSON list with the fields who (surname), task, due (YYYY-MM-DD). Only the JSON.\n\n"
                  "Meier: I'll take care of the new business cards by 15 December.\nKaya: Then I'll order the office "
                  "chairs, I can do that by 10 December.\nSchulz: I'll revise the website texts by the end of the "
                  "year.\nBraun: I'll ask the landlord about the heating by 9 December.\nKaya: Oh, and Ms Schulz has "
                  "already booked the venue for the Christmas party, that's done.",
        "checks": [("json_len", "", 4),
                   ("json_map", "", "who", "due", {"Meier": "2026-12-15", "Kaya": "2026-12-10",
                                                   "Schulz": "2026-12-31", "Braun": "2026-12-09"})],
        "muster": '[{"who": "Meier", "task": "business cards", "due": "2026-12-15"}, {"who": "Kaya", "task": '
                  '"order office chairs", "due": "2026-12-10"}, {"who": "Schulz", "task": "website texts", "due": '
                  '"2026-12-31"}, {"who": "Braun", "task": "ask landlord about heating", "due": "2026-12-09"}]'},
    "umsatz-je-kunde": {
        "prompt": "Analyse the orders. Reply only with JSON: revenue (object customer → sum), top_customer, total.\n\n"
                  "customer,amount\nMeier,120.50\nKaya,89.90\nMeier,45.00\nSchulz,310.00\nKaya,15.10\nBraun,99.99\n"
                  "Meier,230.00\nSchulz,12.50\nBraun,0.01\nKaya,400.00\nSchulz,77.50\nMeier,4.50",
        "checks": [("json", "revenue.Meier", 400, 0.01), ("json", "revenue.Kaya", 505, 0.01),
                   ("json", "revenue.Schulz", 400, 0.01), ("json", "revenue.Braun", 100, 0.01),
                   ("json", "top_customer", "Kaya"), ("json", "total", 1405, 0.01)],
        "muster": '{"revenue": {"Meier": 400.00, "Kaya": 505.00, "Schulz": 400.00, "Braun": 100.00}, '
                  '"top_customer": "Kaya", "total": 1405.00}'},
    "angebot-kalkulieren": {
        "prompt": "Calculate the quote: 3 laptops at €899 each, 3 Office licences at €129 each per year for 2 years, "
                  "setup 4 hours at €85 each. The hardware (laptops only) gets a 10% discount. All prices net, plus "
                  "19% VAT. Reply only with JSON: net, vat, gross (rounded to cents).",
        "checks": [("json", "net", 3541.30, 0.02), ("json", "vat", 672.85, 0.02), ("json", "gross", 4214.15, 0.02)],
        "muster": '{"net": 3541.30, "vat": 672.85, "gross": 4214.15}'},
    "stundenzettel": {
        "prompt": "My timesheet: Mon 8:00–16:30 (30 min break), Tue 7:45–17:15 (45 min break), Wed 9:00–13:00 (no "
                  "break), Thu 8:15–18:00 (60 min break), Fri 8:00–14:30 (30 min break). My contract hours are 38.5. "
                  "Reply only with JSON: total_hours, difference_to_target (negative if I worked less).",
        "checks": [("json", "total_hours", 35.5, 0.01), ("json", "difference_to_target", -3.0, 0.01)],
        "muster": '{"total_hours": 35.5, "difference_to_target": -3.0}'},
    "terminfindung": {
        "prompt": "Find the earliest common 60-minute slot for Lena, Jonas and Petra, Monday or Tuesday, between 9:00 "
                  "and 17:00. 12:00–13:00 is lunch break, no meetings then.\n"
                  "Lena busy: Mon 9:00–11:00, Mon 13:00–14:00, Tue 9:00–10:00\n"
                  "Jonas busy: Mon 10:30–12:30, Mon 14:00–16:00, Tue 10:00–12:00\n"
                  "Petra busy: Mon 12:30–13:30, Mon 16:00–17:00, Tue 9:30–11:00\n"
                  "Last line only 'Meeting: <weekday> <HH:MM>'.",
        "checks": [("regex", r"Meeting:\s*\**(Tue|Tuesday)\w*,?\s*(at\s*)?(13[:.]00|1(:00)?\s*p\.?m)")],
        "muster": "Monday is fully booked, on Tuesday everyone is free from 12:00, after lunch 13:00 works.\n"
                  "Meeting: Tuesday 13:00"},
    "nebenkosten": {
        "prompt": "Check my service charge statement. The building has 480 m² and 14 residents, my flat 72 m², we are "
                  "2 people. Annual costs of the building: property tax €2,400 (by m²), waste €1,680 (by person), "
                  "water €3,360 (by person), cleaning €1,920 (by m²), insurance €1,200 (by m²). I paid 12 × €120 in "
                  "advance. Reply only with JSON: share (my costs), balance (positive if I have to pay extra, "
                  "negative if I get money back).",
        "checks": [("json", "share", 1548, 0.05), ("json", "balance", 108, 0.05)],
        "muster": '{"share": 1548.00, "balance": 108.00}'},
    "jahreszeiten-kind": {
        "prompt": "Explain to a 10-year-old why there are seasons. At most 120 words, no technical terms such as "
                  "ecliptic, perihelion or aphelion.",
        "checks": [("enthaelt", ["tilt", "tipped", "lean", "slant", "angle"]), ("max_woerter", 120),
                   ("fehlt", ["ecliptic", "perihelion", "aphelion"])],
        "muster": "The Earth doesn't spin straight up, it is a little tilted as it travels around the Sun. In summer "
                  "our part of the Earth leans towards the Sun: the Sun is high, shines for a long time and warms a "
                  "lot. In winter our part leans away, the sunlight comes in flat, the days are short and it gets "
                  "cold."},
    "maengelanzeige": {
        "prompt": "Write a letter for me to my landlady, Mrs Shaw: in my flat (7 Linden Way, flat 2B) the heating has "
                  "not worked since 2 December. Set a deadline of 7 days for the repair and reserve the right to "
                  "reduce the rent. Factual, formal. Start with 'Subject: …'.",
        "checks": [("regex", r"^\s*\**Subject:"), ("enthaelt", ["Shaw"]),
                   ("enthaelt", ["2 December", "December 2", "2nd December", "December 2nd", "02.12", "2/12"]),
                   ("enthaelt", ["heating"]), ("enthaelt", ["7 days", "seven days", "7 working days"]),
                   ("enthaelt", ["reduce the rent", "rent reduction", "reduction in rent", "reduction of the rent",
                                 "reduce my rent", "withhold"])],
        "muster": "Subject: Notice of defect – heating failure, 7 Linden Way, flat 2B\n\nDear Mrs Shaw,\n\nsince 2 "
                  "December the heating in my flat has not been working. Please have it repaired within 7 days. I "
                  "reserve the right to reduce the rent.\n\nYours sincerely"},
    "schwaerzen": {
        "prompt": "Replace all personal data with placeholders: names with [NAME], phone numbers with [PHONE], email "
                  "addresses with [EMAIL], IBANs with [IBAN]. Change nothing else, output only the text.\n\n"
                  "Please call back Mr Thomas Albrecht on 0171 2345678 or thomas.albrecht@example.de. Please transfer "
                  "the refund to IBAN DE89 3704 0044 0532 0130 00. His colleague Sabine Roth is available from "
                  "Monday.",
        "checks": [("fehlt", ["Albrecht", "2345678", "example.de", "0532", "Sabine", "Roth"]),
                   ("enthaelt", ["[NAME]"]), ("enthaelt", ["[PHONE]"]), ("enthaelt", ["[EMAIL]"]),
                   ("enthaelt", ["[IBAN]"]), ("enthaelt", ["call back"]), ("enthaelt", ["Monday"])],
        "muster": "Please call back Mr [NAME] on [PHONE] or [EMAIL]. Please transfer the refund to IBAN [IBAN]. His "
                  "colleague [NAME] is available from Monday."},
    "excel-formel": {
        "prompt": "I need an Excel formula for the English Excel version: B2 contains a net amount. C2 should show the "
                  "gross amount with 19% VAT, rounded to 2 decimal places. Output only the formula.",
        "checks": [("regex", r"=\s*ROUND\("), ("regex", r"B2"), ("regex", r"(1\.19|19\s*%|0\.19)"),
                   ("regex", r",\s*2\s*\)")],
        "muster": "=ROUND(B2*1.19,2)"},

    # ── complex ──
    "reise-budget": {
        "prompt": "We are 2 people and want to travel from Berlin to Hamburg on Friday, 2 nights in a double room. We "
                  "must arrive before 18:00, breakfast must be included in the hotel price, everything together at "
                  "most €400. Choose the cheapest suitable combination.\nTrains (price per person, return):\n"
                  "A: dep 15:04, arr 16:58, €59\nB: dep 16:30, arr 18:25, €39\nC: dep 12:10, arr 14:05, €79\n"
                  "Hotels (price per double room per night):\nNord: €129, with breakfast\nHafen: €109, without "
                  "breakfast\nAlster: €139, with breakfast\nReply only with JSON: train (letter), hotel (name), total.",
        "checks": [("json", "train", "A"), ("json", "hotel", "Nord"), ("json", "total", 376, 0.01)],
        "muster": '{"train": "A", "hotel": "Nord", "total": 376}'},
    "postfach-prioritaet": {
        "prompt": "I own a small online shop and have little time. Give each email a priority: high, medium or low. "
                  "Reply only with JSON, the key is the number.\n\n"
                  "1: Hosting provider: \"Your server has been unreachable for 20 minutes, your customers cannot "
                  "order.\"\n2: \"Our newsletter: the best office plants for winter\"\n"
                  "3: Tax office: \"Please submit the missing receipts by tomorrow, otherwise we will estimate.\"\n"
                  "4: Colleague: \"Who is bringing the cake on Friday?\"\n"
                  "5: Customer: \"Can you send me a quote for 40 units by next week?\"\n"
                  "6: Supplier: \"For your information, attached is our 2027 price list, no action needed.\"",
        "checks": [("json", "1", "high"), ("json", "2", "low"), ("json", "3", "high"), ("json", "4", "low"),
                   ("json", "5", "medium"), ("json", "6", "low")],
        "muster": '{"1": "high", "2": "low", "3": "high", "4": "low", "5": "medium", "6": "low"}'},
    "lager-bestellungen": {
        "prompt": "Stock: screws 500, wall plugs 300, brackets 40. Process the orders in this order. An order is only "
                  "delivered in full; if the stock is not enough for one item, the whole order is skipped and the "
                  "stock stays unchanged.\nK1: 200 screws, 100 wall plugs\nK2: 50 brackets\nK3: 250 screws, 20 "
                  "brackets\nK4: 150 wall plugs, 100 screws\nK5: 200 wall plugs\nReply only with JSON: delivered "
                  "(list), not_delivered (list), remaining (object with screws, wall_plugs, brackets).",
        "checks": [("json", "delivered", ["K1", "K3", "K5"]), ("json", "not_delivered", ["K2", "K4"]),
                   ("json", "remaining.screws", 50, 0), ("json", "remaining.wall_plugs", 0, 0),
                   ("json", "remaining.brackets", 20, 0)],
        "muster": '{"delivered": ["K1", "K3", "K5"], "not_delivered": ["K2", "K4"], "remaining": {"screws": 50, '
                  '"wall_plugs": 0, "brackets": 20}}'},
    "wartungsvertrag": {
        "prompt": "Read the contract and answer the questions. Reply only with JSON: first_end_date (YYYY-MM-DD), "
                  "cancel_by (YYYY-MM-DD, receipt by the provider, to end at the first end date), "
                  "max_price_after_first_increase (€ net per month), response_time_hours, "
                  "liability_cap_after_12_months (€ net).\n\n"
                  "Maintenance contract\n§ 1 Subject. The provider maintains the customer's IT systems (server, 12 "
                  "workstations, network).\n§ 2 Term. The contract starts on 1 April 2026 and runs for 12 months. It "
                  "is extended by a further 12 months each time unless it is terminated. Notice of termination must "
                  "reach the provider in writing no later than three months before the end of the term.\n"
                  "§ 3 Fees. The customer pays a monthly flat fee of €249 net. The provider may adjust the fee at "
                  "most once a year by at most 5%; it announces this at least six weeks in advance.\n§ 4 Response "
                  "time. In the event of faults, the provider responds on working days (Mon–Fri, 8 am–5 pm) within "
                  "4 hours.\n§ 5 Liability. Liability is limited to the sum of the flat fees paid in the last 12 "
                  "months, except in cases of intent and gross negligence.",
        "checks": [("json", "first_end_date", "2027-03-31"), ("json", "cancel_by", "2026-12-31"),
                   ("json", "max_price_after_first_increase", 261.45, 0.01), ("json", "response_time_hours", 4, 0),
                   ("json", "liability_cap_after_12_months", 2988, 0.01)],
        "muster": '{"first_end_date": "2027-03-31", "cancel_by": "2026-12-31", "max_price_after_first_increase": '
                  '261.45, "response_time_hours": 4, "liability_cap_after_12_months": 2988}'},
    "dienstplan": {
        "prompt": "Make the staff rota for our café, Monday to Saturday. Each day has an early shift and a late shift "
                  "with exactly one person each; nobody works two shifts on the same day.\n"
                  "Anna: at most 4 shifts, never on Saturdays\nBen: early shifts only, at most 5\n"
                  "Cem: at most 3 shifts\nDana: at most 5 shifts, never on Mondays and never on Tuesdays\n"
                  "Reply only with JSON in this form: {\"Mon\": {\"early\": \"Name\", \"late\": \"Name\"}, \"Tue\": "
                  "…, \"Sat\": …}",
        "checks": [("pruefe", "dienstplan")],
        "muster": '{"Mon": {"early": "Ben", "late": "Anna"}, "Tue": {"early": "Ben", "late": "Anna"}, "Wed": '
                  '{"early": "Ben", "late": "Anna"}, "Thu": {"early": "Ben", "late": "Dana"}, "Fri": {"early": "Cem", '
                  '"late": "Dana"}, "Sat": {"early": "Ben", "late": "Dana"}}'},
    "umzug-plan": {
        "prompt": "My move has these tasks (duration in days, prerequisites in brackets). Tasks without a shared "
                  "prerequisite can run in parallel; a task only starts when all its prerequisites are done.\n"
                  "A Get boxes: 1\nB Pack boxes: 4 (after A)\nC Reserve moving van: 2\nD Dismantle furniture: 2 "
                  "(after B)\nE Do the move: 1 (after C and D)\nF Paint the old flat: 3 (after E)\nG Transfer "
                  "internet contract: 1 (after E)\nH Hand over the old flat: 1 (after F)\n"
                  "After how many days at the earliest is everything done? Last line only 'Result: <number>'.",
        "checks": [("zahl", "Result", 12, 0)],
        "muster": "Longest path A–B–D–E–F–H: 1+4+2+1+3+1 = 12 days.\nResult: 12"},
    "mahnliste": {
        "prompt": "Today is 7 December 2026. All invoices are payable within 14 days of the invoice date. Which open "
                  "invoices are more than 30 days overdue (counted from the due date)? Reply only with JSON: remind "
                  "(list of invoice numbers), total.\n\n"
                  "R-101 Müller Ltd, €1,200.00, invoice date 2026-10-02\nR-102 Ott Bakery, €340.50, 2026-11-10\n"
                  "R-103 Weber Law, €2,150.00, 2026-10-15\nR-104 Kern Motors, €99.90, 2026-11-01\n"
                  "R-105 Dr Lang Practice, €780.00, 2026-09-20",
        "checks": [("json", "remind", ["R-101", "R-103", "R-105"]), ("json", "total", 4130, 0.01)],
        "muster": '{"remind": ["R-101", "R-103", "R-105"], "total": 4130.00}'},
    "stromtarif": {
        "prompt": "We use 2,800 kWh of electricity per year. Which tariff is the cheapest over 2 years in total?\n"
                  "Sun: standing charge €12.50/month, 31.0 ct/kWh, new customer bonus €120 once\n"
                  "Wind: standing charge €9.90/month, 33.5 ct/kWh, no bonus\n"
                  "Water: standing charge €15.00/month, 29.9 ct/kWh, new customer bonus €60 once\n"
                  "Reply only with JSON: tariff, cost_2_years.",
        "checks": [("json", "tariff", "Sun"), ("json", "cost_2_years", 1916, 0.05)],
        "muster": '{"tariff": "Sun", "cost_2_years": 1916.00}'},
    "mailverlauf": {
        "prompt": "Summarise the email thread for my boss: two sections headed 'Decided' and 'Open', at most 120 "
                  "words.\n\n"
                  "Mail 1 (us, 1 Dec): We would like to order 200 packs of coffee beans. Your price of €16.50 per "
                  "pack is too high for us, can you go lower?\n"
                  "Mail 2 (supplier, 2 Dec): For 200 packs we can offer €15.50.\n"
                  "Mail 3 (us, 2 Dec): €14.90 and 30 days payment terms, then we order right away.\n"
                  "Mail 4 (supplier, 3 Dec): Agreed: €14.90 per pack, 30 days payment terms. We will tell you by "
                  "Friday whether we can deliver in week 3. From January Ms Yilmaz will be your contact.\n"
                  "Mail 5 (us, 3 Dec): Thank you, we are waiting for your confirmation of the delivery date.",
        "checks": [("enthaelt", ["14.90", "14,90"]), ("enthaelt", ["200"]), ("enthaelt", ["30 days"]),
                   ("enthaelt", ["Yilmaz"]), ("enthaelt", ["week 3", "calendar week 3", "CW 3", "CW3", "KW 3"]),
                   ("regex", r"Decided"), ("regex", r"Open"), ("max_woerter", 120)],
        "muster": "Decided\n- 200 packs of coffee beans at €14.90 per pack (instead of €16.50)\n- 30 days payment terms"
                  "\n- From January Ms Yilmaz is our contact\n\nOpen\n- Delivery in week 3: the supplier confirms by "
                  "Friday"},
}
