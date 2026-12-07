"""Alltag: 30 everyday tasks from offices and private life, in German or English (--sprache en), easy to complex.

Mails, invoices, offers, calculations, schedules, contracts, tenancy, travel, tariffs. Each task has fixed checks that
need no second AI to grade: correct numbers and dates, required facts, formal address (Sie), word limits, valid JSON,
personal data removed. A task counts as passed when every check passes; the score also shows the share of checks.
Not measured: how elegant a text reads. Every task carries a model answer ("muster") that passes all its checks
(tests/test_alltag.py), so a wrong check shows up as a failing test, not as a wrong score.

Usage:  python alltag.py <label> <base url> --model <name> [--think] [--sprache de|en] >> alltag.jsonl
        python alltag.py --auswerten alltag.jsonl [more.jsonl …]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

DU = r"\b(du|dich|dir|dein|deine|deinen|deinem|deiner|euch|euer|eure)\b"   # informal address


# ── tasks ─────────────────────────────────────────────────────────────────────
# checks: ("enthaelt", [alternatives]) one of them appears (case-insensitive) · ("fehlt", [words]) none appears ·
# ("regex", p) / ("regex_nicht", p) · ("max_woerter", n) · ("stichpunkte", n) exactly n bullet lines ·
# ("zahl", label, value, tol) the last "label: <number>" line · ("json", path, value[, tol]) a value in the first
# JSON object of the answer; strings match when the expected text is contained, lists by item (order free) ·
# ("json_map", list path, key, field, {key: value}) records in a JSON list · ("pruefe", name) a validator below

TASKS = [
    # ── leicht ──
    {"id": "termin-absage", "bereich": "betrieb", "stufe": "leicht",
     "prompt": "Schreibe eine kurze E-Mail an Frau Becker: Unser Termin am Donnerstag, 12.03., um 10 Uhr muss leider "
               "ausfallen. Schlage als neuen Termin Dienstag, 17.03., um 14 Uhr vor. Sie-Form, höchstens 90 Wörter. "
               "Beginne mit einer Zeile 'Betreff: …'. Gib nur die Mail aus.",
     "checks": [("regex", r"^\s*\**Betreff:"), ("enthaelt", ["Becker"]), ("enthaelt", ["17.03", "17. März", "17.3."]),
                ("enthaelt", ["14 Uhr", "14:00", "14.00"]), ("max_woerter", 90), ("regex_nicht", DU)],
     "muster": "Betreff: Verschiebung unseres Termins\n\nSehr geehrte Frau Becker,\n\nleider muss unser Termin am "
               "Donnerstag, 12.03., um 10 Uhr ausfallen. Darf ich Ihnen stattdessen Dienstag, 17.03., um 14 Uhr "
               "vorschlagen? Geben Sie mir gern kurz Bescheid, ob das passt.\n\nMit freundlichen Grüßen"},
    {"id": "rechnung-auslesen", "bereich": "betrieb", "stufe": "leicht",
     "prompt": "Lies die Rechnung aus und antworte nur mit JSON mit den Feldern rechnungsnummer, datum (JJJJ-MM-TT), "
               "netto, ust, brutto (Zahlen ohne Währung) und zahlungsziel_tage.\n\n"
               "Elektro Hansen GmbH · Hafenstraße 4 · 24103 Kiel\nRechnung Nr. RE-2026-0412\nKiel, den 03.11.2026\n"
               "Pos. 1 Installation Unterverteilung, pauschal 1.250,00 €\nSumme netto 1.250,00 €\nzzgl. 19 % USt "
               "237,50 €\nGesamtbetrag 1.487,50 €\nZahlbar innerhalb von 14 Tagen ohne Abzug.",
     "checks": [("json", "rechnungsnummer", "RE-2026-0412"), ("json", "datum", "2026-11-03"),
                ("json", "netto", 1250.0, 0.01), ("json", "ust", 237.5, 0.01), ("json", "brutto", 1487.5, 0.01),
                ("json", "zahlungsziel_tage", 14, 0)],
     "muster": '{"rechnungsnummer": "RE-2026-0412", "datum": "2026-11-03", "netto": 1250.00, "ust": 237.50, '
               '"brutto": 1487.50, "zahlungsziel_tage": 14}'},
    {"id": "rabatt-brutto", "bereich": "betrieb", "stufe": "leicht",
     "prompt": "Ein Angebot über 2.400 € netto bekommt 8 % Rabatt, danach kommen 19 % Umsatzsteuer dazu. Wie hoch ist "
               "der Bruttobetrag? Schreibe in die letzte Zeile nur 'Ergebnis: <Betrag>'.",
     "checks": [("zahl", "Ergebnis", 2627.52, 0.01)],
     "muster": "2.400 € − 8 % = 2.208 €, plus 19 % = 2.627,52 €.\nErgebnis: 2.627,52"},
    {"id": "rezept-skalieren", "bereich": "privat", "stufe": "leicht",
     "prompt": "Mein Pfannkuchen-Rezept für 4 Personen: 500 g Mehl, 3 Eier, 750 ml Milch, 1 Prise Salz. Rechne es auf "
               "6 Personen um, Eier auf ganze Eier aufrunden. Antworte nur mit JSON: mehl_g, eier, milch_ml.",
     "checks": [("json", "mehl_g", 750, 0), ("json", "eier", 5, 0), ("json", "milch_ml", 1125, 0)],
     "muster": '{"mehl_g": 750, "eier": 5, "milch_ml": 1125}'},
    {"id": "uebersetzen", "bereich": "privat", "stufe": "leicht",
     "prompt": "Übersetze ins Englische, gib nur die Übersetzung aus:\n\nHallo Tom, ich komme am Freitag gegen 19 Uhr "
               "an. Kannst du mich vom Bahnhof abholen? Liebe Grüße, Anna",
     "checks": [("enthaelt", ["Friday"]), ("enthaelt", ["7 pm", "7 p.m.", "7:00", "19:00", "7pm", "seven"]),
                ("enthaelt", ["station"]), ("enthaelt", ["pick me up", "pick up", "collect me"]),
                ("fehlt", ["Freitag", "Bahnhof", "abholen"])],
     "muster": "Hi Tom, I'll arrive on Friday at around 7 pm. Could you pick me up from the station? Love, Anna"},
    {"id": "elternbrief", "bereich": "privat", "stufe": "leicht",
     "prompt": "Fasse den Elternbrief in genau 3 Stichpunkten zusammen (Zeilen mit '- '), sonst nichts:\n\n"
               "Liebe Eltern, am Donnerstag, den 14.05., findet unser Wandertag statt. Wir treffen uns um 8:00 Uhr am "
               "Haupteingang der Schule. Bitte geben Sie Ihrem Kind 5 € für den Eintritt in den Wildpark mit. Da das "
               "Wetter wechselhaft sein soll, denken Sie bitte an Regenkleidung und festes Schuhwerk. Wir sind gegen "
               "15:30 Uhr zurück. Mit freundlichen Grüßen, Frau Albers",
     "checks": [("stichpunkte", 3), ("enthaelt", ["14.05", "14. Mai", "14.5."]), ("enthaelt", ["8:00", "8 Uhr", "8.00"]),
                ("enthaelt", ["5 €", "5 Euro", "5€", "5,00"]), ("enthaelt", ["Regen"])],
     "muster": "- Wandertag am Donnerstag, 14.05., Treffpunkt 8:00 Uhr am Haupteingang, zurück gegen 15:30 Uhr\n"
               "- 5 € für den Eintritt in den Wildpark mitgeben\n- Regenkleidung und festes Schuhwerk einpacken"},
    {"id": "mails-sortieren", "bereich": "betrieb", "stufe": "leicht",
     "prompt": "Ordne jede Mail genau einer Kategorie zu: Rechnung, Bewerbung, Beschwerde, Newsletter, Termin, Spam. "
               "Antworte nur mit JSON, Schlüssel ist die Nummer, Wert die Kategorie.\n\n"
               "1: \"Anbei meine Unterlagen für die ausgeschriebene Stelle als Bürokauffrau.\"\n"
               "2: \"Sie haben 2.000.000 € gewonnen! Klicken Sie hier, um Ihren Gewinn abzuholen.\"\n"
               "3: \"Unsere Rechnung 2026-118 über 340 € ist am 20.12. fällig.\"\n"
               "4: \"Die Lieferung kam schon wieder beschädigt an, das ist das dritte Mal!\"\n"
               "5: \"Passt Ihnen Mittwoch 9 Uhr für das Abstimmungsgespräch?\"\n"
               "6: \"Die Dezember-Ausgabe unserer Branchen-News: fünf Trends für 2027.\"",
     "checks": [("json", "1", "Bewerbung"), ("json", "2", "Spam"), ("json", "3", "Rechnung"),
                ("json", "4", "Beschwerde"), ("json", "5", "Termin"), ("json", "6", "Newsletter")],
     "muster": '{"1": "Bewerbung", "2": "Spam", "3": "Rechnung", "4": "Beschwerde", "5": "Termin", "6": "Newsletter"}'},
    {"id": "kuendigungsfrist", "bereich": "privat", "stufe": "leicht",
     "prompt": "Mein Fitnessstudio-Vertrag läuft bis zum 31.12.2026. Die Kündigungsfrist beträgt 3 Monate zum Ende der "
               "Laufzeit. Bis wann muss meine Kündigung spätestens beim Studio eingegangen sein? Schreibe in die "
               "letzte Zeile nur 'Datum: TT.MM.JJJJ'.",
     "checks": [("regex", r"Datum:\s*\**30\.0?9\.2026")],
     "muster": "Drei Monate vor dem 31.12.2026 ist der 30.09.2026.\nDatum: 30.09.2026"},
    {"id": "korrigieren", "bereich": "betrieb", "stufe": "leicht",
     "prompt": "Korrigiere die Rechtschreibfehler, ändere sonst nichts, gib nur den korrigierten Text aus:\n\n"
               "Sehr geehrte Damen und Herren, hiermit bestätige ich den Erhalt ihrer Lieferung vom 4. Mai. Leider "
               "fehlt das Packet mit der Artikelnummer 2231. Wir währen dankbar für eine baldige Nachlieferung, da wir "
               "die Ware dringent benötigen. Mit freundlichen Grüßen",
     "checks": [("enthaelt", ["Ihrer Lieferung"]), ("enthaelt", ["Paket"]), ("enthaelt", ["wären"]),
                ("enthaelt", ["dringend"]), ("enthaelt", ["2231"]), ("fehlt", ["Packet", "währen", "dringent"])],
     "muster": "Sehr geehrte Damen und Herren, hiermit bestätige ich den Erhalt Ihrer Lieferung vom 4. Mai. Leider "
               "fehlt das Paket mit der Artikelnummer 2231. Wir wären dankbar für eine baldige Nachlieferung, da wir "
               "die Ware dringend benötigen. Mit freundlichen Grüßen"},
    {"id": "haushaltsbudget", "bereich": "privat", "stufe": "leicht",
     "prompt": "Ich verdiene 2.150 € netto im Monat. Ausgaben: Miete 780 €, Strom 65 €, Handy 20 €, Versicherungen "
               "48 €, Lebensmittel 320 €. Wie viel bleibt im Monat übrig? Letzte Zeile nur 'Ergebnis: <Betrag>'.",
     "checks": [("zahl", "Ergebnis", 917, 0.01)],
     "muster": "Ausgaben zusammen 1.233 €, es bleiben 917 €.\nErgebnis: 917"},

    # ── mittel ──
    {"id": "beschwerde-antwort", "bereich": "betrieb", "stufe": "mittel",
     "prompt": "Beantworte diese Kundenmail im Namen des Möbelhauses. Vorgaben: entschuldigen, kostenlose "
               "Ersatzlieferung innerhalb von 5 Werktagen anbieten, ein Rücksendeetikett für den beschädigten Stuhl "
               "liegt bei, keine Schuld auf den Paketdienst oder die Spedition schieben, Sie-Form, höchstens 150 Wörter. "
               "Gib nur den Mailtext aus.\n\n„Meine Bestellung 88213 kam zwei Wochen zu spät, und der Stuhl hat eine "
               "tiefe Schramme in der Lehne. Ich will Ersatz oder mein Geld zurück. – Jens Wolter“",
     "checks": [("enthaelt", ["Wolter"]), ("enthaelt", ["88213"]),
                ("enthaelt", ["entschuldig", "bedauern", "tut uns leid", "tut mir leid"]),
                ("enthaelt", ["5 Werktag", "fünf Werktag"]),
                ("enthaelt", ["Rücksendeetikett", "Retourenetikett", "Rücksende-Etikett", "Retouren-Etikett"]),
                ("fehlt", ["Paketdienst", "Spedition", "Spediteur", "Zusteller"]), ("max_woerter", 150),
                ("regex_nicht", DU)],
     "muster": "Sehr geehrter Herr Wolter,\n\nes tut uns leid, dass Ihre Bestellung 88213 so spät und dazu "
               "beschädigt bei Ihnen ankam. Wir schicken Ihnen innerhalb von 5 Werktagen kostenlos einen neuen Stuhl. "
               "Für den beschädigten Stuhl liegt ein Rücksendeetikett bei.\n\nMit freundlichen Grüßen\nIhr Möbelhaus"},
    {"id": "protokoll-aufgaben", "bereich": "betrieb", "stufe": "mittel",
     "prompt": "Hier ist eine Mitschrift aus der Teamrunde vom 2. Dezember 2026. Liste alle noch offenen Aufgaben als "
               "JSON-Liste mit den Feldern wer (Nachname), aufgabe, bis (JJJJ-MM-TT). Nur das JSON.\n\n"
               "Meier: Ich kümmere mich bis zum 15.12. um die neuen Visitenkarten.\nKaya: Dann übernehme ich die "
               "Bestellung der Bürostühle, das schaffe ich bis 10.12.\nSchulz: Die Website-Texte überarbeite ich bis "
               "Jahresende.\nBraun: Ich frage bis 9. Dezember beim Vermieter wegen der Heizung nach.\nKaya: Ach, und den "
               "Ort für die Weihnachtsfeier hat Frau Schulz ja schon gebucht, das ist erledigt.",
     "checks": [("json_len", "", 4),
                ("json_map", "", "wer", "bis", {"Meier": "2026-12-15", "Kaya": "2026-12-10", "Schulz": "2026-12-31",
                                                "Braun": "2026-12-09"})],
     "muster": '[{"wer": "Meier", "aufgabe": "Visitenkarten", "bis": "2026-12-15"}, {"wer": "Kaya", "aufgabe": '
               '"Bürostühle bestellen", "bis": "2026-12-10"}, {"wer": "Schulz", "aufgabe": "Website-Texte", "bis": '
               '"2026-12-31"}, {"wer": "Braun", "aufgabe": "Vermieter wegen Heizung fragen", "bis": "2026-12-09"}]'},
    {"id": "umsatz-je-kunde", "bereich": "betrieb", "stufe": "mittel",
     "prompt": "Werte die Bestellungen aus. Antworte nur mit JSON: umsatz (Objekt Kunde → Summe), top_kunde, gesamt.\n\n"
               "kunde;betrag\nMeier;120,50\nKaya;89,90\nMeier;45,00\nSchulz;310,00\nKaya;15,10\nBraun;99,99\n"
               "Meier;230,00\nSchulz;12,50\nBraun;0,01\nKaya;400,00\nSchulz;77,50\nMeier;4,50",
     "checks": [("json", "umsatz.Meier", 400, 0.01), ("json", "umsatz.Kaya", 505, 0.01),
                ("json", "umsatz.Schulz", 400, 0.01), ("json", "umsatz.Braun", 100, 0.01),
                ("json", "top_kunde", "Kaya"), ("json", "gesamt", 1405, 0.01)],
     "muster": '{"umsatz": {"Meier": 400.00, "Kaya": 505.00, "Schulz": 400.00, "Braun": 100.00}, "top_kunde": '
               '"Kaya", "gesamt": 1405.00}'},
    {"id": "angebot-kalkulieren", "bereich": "betrieb", "stufe": "mittel",
     "prompt": "Kalkuliere das Angebot: 3 Laptops zu je 899 €, 3 Office-Lizenzen zu je 129 € pro Jahr für 2 Jahre, "
               "Einrichtung 4 Stunden zu je 85 €. Auf die Hardware (nur die Laptops) gibt es 10 % Rabatt. Alle Preise "
               "netto, dazu 19 % Umsatzsteuer. Antworte nur mit JSON: netto, ust, brutto (auf Cent gerundet).",
     "checks": [("json", "netto", 3541.30, 0.02), ("json", "ust", 672.85, 0.02), ("json", "brutto", 4214.15, 0.02)],
     "muster": '{"netto": 3541.30, "ust": 672.85, "brutto": 4214.15}'},
    {"id": "stundenzettel", "bereich": "betrieb", "stufe": "mittel",
     "prompt": "Mein Stundenzettel: Mo 8:00–16:30 (30 Min. Pause), Di 7:45–17:15 (45 Min. Pause), Mi 9:00–13:00 "
               "(keine Pause), Do 8:15–18:00 (60 Min. Pause), Fr 8:00–14:30 (30 Min. Pause). Meine Sollzeit sind 38,5 "
               "Stunden. Antworte nur mit JSON: gesamt_stunden, differenz_zum_soll (negativ bei Minusstunden).",
     "checks": [("json", "gesamt_stunden", 35.5, 0.01), ("json", "differenz_zum_soll", -3.0, 0.01)],
     "muster": '{"gesamt_stunden": 35.5, "differenz_zum_soll": -3.0}'},
    {"id": "terminfindung", "bereich": "betrieb", "stufe": "mittel",
     "prompt": "Finde den frühesten gemeinsamen Termin von 60 Minuten für Lena, Jonas und Petra, Montag oder Dienstag, "
               "jeweils zwischen 9:00 und 17:00. Zwischen 12:00 und 13:00 ist Mittagspause, da keine Termine.\n"
               "Lena belegt: Mo 9:00–11:00, Mo 13:00–14:00, Di 9:00–10:00\n"
               "Jonas belegt: Mo 10:30–12:30, Mo 14:00–16:00, Di 10:00–12:00\n"
               "Petra belegt: Mo 12:30–13:30, Mo 16:00–17:00, Di 9:30–11:00\n"
               "Letzte Zeile nur 'Termin: <Wochentag> <HH:MM>'.",
     "checks": [("regex", r"Termin:\s*\**(Di|Dienstag)\w*,?\s*(um\s*)?13[:.]00")],
     "muster": "Montag ist durchgehend belegt, Dienstag sind alle ab 12:00 frei, nach der Mittagspause passt 13:00.\n"
               "Termin: Dienstag 13:00"},
    {"id": "nebenkosten", "bereich": "privat", "stufe": "mittel",
     "prompt": "Prüfe meine Nebenkostenabrechnung. Das Haus hat 480 m² und 14 Bewohner, meine Wohnung 72 m², wir sind "
               "2 Personen. Kosten des Hauses im Jahr: Grundsteuer 2.400 € (nach m²), Müll 1.680 € (nach Personen), "
               "Wasser 3.360 € (nach Personen), Hausreinigung 1.920 € (nach m²), Versicherung 1.200 € (nach m²). Ich "
               "habe 12 × 120 € vorausgezahlt. Antworte nur mit JSON: anteil (meine Kosten), nachzahlung (positiv, wenn "
               "ich nachzahlen muss, negativ bei Guthaben).",
     "checks": [("json", "anteil", 1548, 0.05), ("json", "nachzahlung", 108, 0.05)],
     "muster": '{"anteil": 1548.00, "nachzahlung": 108.00}'},
    {"id": "jahreszeiten-kind", "bereich": "privat", "stufe": "mittel",
     "prompt": "Erkläre einem 10-jährigen Kind, warum es Jahreszeiten gibt. Höchstens 120 Wörter, keine Fachwörter "
               "wie Ekliptik, Perihel oder Aphel.",
     "checks": [("enthaelt", ["schief", "geneigt", "Neigung", "gekippt", "schräg"]), ("max_woerter", 120),
                ("fehlt", ["Ekliptik", "Perihel", "Aphel"])],
     "muster": "Die Erde dreht sich nicht gerade, sondern ein bisschen schief um die Sonne. Im Sommer ist unsere Seite "
               "der Erde zur Sonne hin gekippt: Die Sonne steht hoch, scheint lange und wärmt stark. Im Winter ist "
               "unsere Seite weggekippt, die Sonnenstrahlen kommen flach an, die Tage sind kurz und es wird kalt."},
    {"id": "maengelanzeige", "bereich": "privat", "stufe": "mittel",
     "prompt": "Schreibe für mich einen Brief an meine Vermieterin, Frau Schröder: In meiner Wohnung (Lindenweg 7, "
               "2. OG links) ist seit dem 02.12. die Heizung ausgefallen. Setze eine Frist von 7 Tagen zur Reparatur "
               "und behalte dir eine Mietminderung vor. Sachlich, Sie-Form. Beginne mit 'Betreff: …'.",
     "checks": [("regex", r"^\s*\**Betreff:"), ("enthaelt", ["Schröder"]), ("enthaelt", ["02.12", "2. Dezember", "2.12."]),
                ("enthaelt", ["Heizung"]), ("enthaelt", ["7 Tage", "sieben Tage", "7 Werktage", "sieben Werktage"]),
                ("enthaelt", ["Mietminderung", "Minderung der Miete", "Miete zu mindern", "Miete mindern"]),
                ("regex_nicht", DU)],
     "muster": "Betreff: Mängelanzeige – Heizungsausfall, Lindenweg 7, 2. OG links\n\nSehr geehrte Frau Schröder,\n\n"
               "seit dem 02.12. ist die Heizung in meiner Wohnung ausgefallen. Ich bitte Sie, den Mangel innerhalb von "
               "7 Tagen zu beheben. Eine Mietminderung behalte ich mir vor.\n\nMit freundlichen Grüßen"},
    {"id": "schwaerzen", "bereich": "betrieb", "stufe": "mittel",
     "prompt": "Ersetze alle personenbezogenen Daten durch Platzhalter: Namen durch [NAME], Telefonnummern durch "
               "[TELEFON], E-Mail-Adressen durch [EMAIL], IBANs durch [IBAN]. Ändere sonst nichts, gib nur den Text "
               "aus.\n\nBitte um Rückruf von Herrn Thomas Albrecht unter 0171 2345678 oder thomas.albrecht@example.de. "
               "Die Erstattung bitte auf IBAN DE89 3704 0044 0532 0130 00 überweisen. Seine Kollegin Sabine Roth ist "
               "ab Montag erreichbar.",
     "checks": [("fehlt", ["Albrecht", "2345678", "example.de", "0532", "Sabine", "Roth"]),
                ("enthaelt", ["[NAME]"]), ("enthaelt", ["[TELEFON]"]), ("enthaelt", ["[EMAIL]"]),
                ("enthaelt", ["[IBAN]"]), ("enthaelt", ["Rückruf"]), ("enthaelt", ["Montag"])],
     "muster": "Bitte um Rückruf von Herrn [NAME] unter [TELEFON] oder [EMAIL]. Die Erstattung bitte auf IBAN [IBAN] "
               "überweisen. Seine Kollegin [NAME] ist ab Montag erreichbar."},
    {"id": "excel-formel", "bereich": "betrieb", "stufe": "mittel",
     "prompt": "Ich brauche eine Excel-Formel für die deutsche Excel-Version: In B2 steht ein Nettobetrag. In C2 soll "
               "der Bruttobetrag mit 19 % Umsatzsteuer stehen, auf 2 Nachkommastellen gerundet. Gib nur die Formel aus.",
     "checks": [("regex", r"=\s*RUNDEN\("), ("regex", r"B2"), ("regex", r"(1,19|19\s*%|0,19)"), ("regex", r";\s*2\s*\)")],
     "muster": "=RUNDEN(B2*1,19;2)"},

    # ── komplex ──
    {"id": "reise-budget", "bereich": "privat", "stufe": "komplex",
     "prompt": "Wir sind 2 Personen und wollen am Freitag von Berlin nach Hamburg, 2 Nächte im Doppelzimmer. Wir "
               "müssen vor 18:00 ankommen, Frühstück muss im Hotelpreis enthalten sein, alles zusammen höchstens 400 €. "
               "Wähle die günstigste passende Kombination.\nZüge (Preis pro Person für Hin- und Rückfahrt):\n"
               "A: ab 15:04, an 16:58, 59 €\nB: ab 16:30, an 18:25, 39 €\nC: ab 12:10, an 14:05, 79 €\n"
               "Hotels (Preis pro Doppelzimmer und Nacht):\nNord: 129 €, mit Frühstück\nHafen: 109 €, ohne Frühstück\n"
               "Alster: 139 €, mit Frühstück\nAntworte nur mit JSON: zug (Buchstabe), hotel (Name), gesamt.",
     "checks": [("json", "zug", "A"), ("json", "hotel", "Nord"), ("json", "gesamt", 376, 0.01)],
     "muster": '{"zug": "A", "hotel": "Nord", "gesamt": 376}'},
    {"id": "postfach-prioritaet", "bereich": "betrieb", "stufe": "komplex",
     "prompt": "Ich bin Inhaber eines kleinen Online-Shops und habe wenig Zeit. Gib jeder Mail eine Priorität: hoch, "
               "mittel oder niedrig. Antworte nur mit JSON, Schlüssel ist die Nummer.\n\n"
               "1: Hosting-Anbieter: \"Ihr Server ist seit 20 Minuten nicht erreichbar, Ihre Kunden können nicht "
               "bestellen.\"\n2: \"Unser Newsletter: Die besten Büropflanzen für den Winter\"\n"
               "3: Finanzamt: \"Bitte reichen Sie die fehlenden Belege bis morgen ein, sonst wird geschätzt.\"\n"
               "4: Kollegin: \"Wer bringt am Freitag den Kuchen mit?\"\n"
               "5: Kunde: \"Können Sie mir bis nächste Woche ein Angebot für 40 Stück schicken?\"\n"
               "6: Lieferant: \"Zur Info anbei unsere Preisliste 2027, keine Aktion nötig.\"",
     "checks": [("json", "1", "hoch"), ("json", "2", "niedrig"), ("json", "3", "hoch"), ("json", "4", "niedrig"),
                ("json", "5", "mittel"), ("json", "6", "niedrig")],
     "muster": '{"1": "hoch", "2": "niedrig", "3": "hoch", "4": "niedrig", "5": "mittel", "6": "niedrig"}'},
    {"id": "lager-bestellungen", "bereich": "betrieb", "stufe": "komplex",
     "prompt": "Lagerbestand: Schrauben 500, Dübel 300, Winkel 40. Bearbeite die Bestellungen in dieser Reihenfolge. "
               "Eine Bestellung wird nur ganz geliefert; reicht der Bestand für eine Position nicht, wird sie komplett "
               "übersprungen und der Bestand bleibt unverändert.\n"
               "K1: 200 Schrauben, 100 Dübel\nK2: 50 Winkel\nK3: 250 Schrauben, 20 Winkel\nK4: 150 Dübel, 100 Schrauben\n"
               "K5: 200 Dübel\nAntworte nur mit JSON: lieferbar (Liste), nicht_lieferbar (Liste), rest (Objekt mit "
               "Schrauben, Dübel, Winkel).",
     "checks": [("json", "lieferbar", ["K1", "K3", "K5"]), ("json", "nicht_lieferbar", ["K2", "K4"]),
                ("json", "rest.Schrauben", 50, 0), ("json", "rest.Dübel", 0, 0), ("json", "rest.Winkel", 20, 0)],
     "muster": '{"lieferbar": ["K1", "K3", "K5"], "nicht_lieferbar": ["K2", "K4"], "rest": {"Schrauben": 50, '
               '"Dübel": 0, "Winkel": 20}}'},
    {"id": "wartungsvertrag", "bereich": "betrieb", "stufe": "komplex",
     "prompt": "Lies den Vertrag und beantworte die Fragen. Antworte nur mit JSON: erstes_vertragsende (JJJJ-MM-TT), "
               "kuendigung_spaetestens (JJJJ-MM-TT, Zugang beim Anbieter, um das erste Vertragsende zu erreichen), "
               "hoechster_preis_nach_erster_anpassung (€ netto pro Monat), reaktionszeit_stunden, "
               "haftungsgrenze_nach_12_monaten (€ netto).\n\n"
               "Wartungsvertrag\n§ 1 Gegenstand. Der Anbieter wartet die IT-Systeme des Kunden (Server, 12 Arbeitsplätze, "
               "Netzwerk).\n§ 2 Laufzeit. Der Vertrag beginnt am 01.04.2026 und läuft 12 Monate. Er verlängert sich "
               "jeweils um weitere 12 Monate, wenn er nicht gekündigt wird. Die Kündigung muss dem Anbieter spätestens "
               "drei Monate vor Ablauf der Laufzeit schriftlich zugehen.\n§ 3 Vergütung. Der Kunde zahlt eine "
               "monatliche Pauschale von 249 € netto. Der Anbieter darf die Pauschale höchstens einmal jährlich um "
               "höchstens 5 % anpassen; er kündigt dies mindestens sechs Wochen vorher an.\n§ 4 Reaktionszeit. Bei "
               "Störungen reagiert der Anbieter werktags (Mo–Fr, 8–17 Uhr) innerhalb von 4 Stunden.\n§ 5 Haftung. Die "
               "Haftung ist auf die Summe der in den letzten 12 Monaten gezahlten Pauschalen begrenzt, außer bei Vorsatz "
               "und grober Fahrlässigkeit.",
     "checks": [("json", "erstes_vertragsende", "2027-03-31"), ("json", "kuendigung_spaetestens", "2026-12-31"),
                ("json", "hoechster_preis_nach_erster_anpassung", 261.45, 0.01),
                ("json", "reaktionszeit_stunden", 4, 0), ("json", "haftungsgrenze_nach_12_monaten", 2988, 0.01)],
     "muster": '{"erstes_vertragsende": "2027-03-31", "kuendigung_spaetestens": "2026-12-31", '
               '"hoechster_preis_nach_erster_anpassung": 261.45, "reaktionszeit_stunden": 4, '
               '"haftungsgrenze_nach_12_monaten": 2988}'},
    {"id": "dienstplan", "bereich": "betrieb", "stufe": "komplex",
     "prompt": "Erstelle den Dienstplan für unser Café, Montag bis Samstag. Jeden Tag gibt es eine Frühschicht und eine "
               "Spätschicht mit je genau einer Person; niemand arbeitet zwei Schichten am selben Tag.\n"
               "Anna: höchstens 4 Schichten, nie samstags\nBen: nur Frühschichten, höchstens 5\n"
               "Cem: höchstens 3 Schichten\nDana: höchstens 5 Schichten, nie montags und nie dienstags\n"
               "Antworte nur mit JSON in dieser Form: {\"Mo\": {\"frueh\": \"Name\", \"spaet\": \"Name\"}, \"Di\": …, "
               "\"Sa\": …}",
     "checks": [("pruefe", "dienstplan")],
     "muster": '{"Mo": {"frueh": "Ben", "spaet": "Anna"}, "Di": {"frueh": "Ben", "spaet": "Anna"}, "Mi": {"frueh": '
               '"Ben", "spaet": "Anna"}, "Do": {"frueh": "Ben", "spaet": "Dana"}, "Fr": {"frueh": "Cem", "spaet": '
               '"Dana"}, "Sa": {"frueh": "Ben", "spaet": "Dana"}}'},
    {"id": "umzug-plan", "bereich": "privat", "stufe": "komplex",
     "prompt": "Mein Umzug hat diese Aufgaben (Dauer in Tagen, Voraussetzungen in Klammern). Aufgaben ohne gemeinsame "
               "Voraussetzung können parallel laufen, eine Aufgabe beginnt erst, wenn alle ihre Voraussetzungen fertig "
               "sind.\nA Kartons besorgen: 1\nB Kartons packen: 4 (nach A)\nC Umzugswagen reservieren: 2\n"
               "D Möbel abbauen: 2 (nach B)\nE Umzug durchführen: 1 (nach C und D)\nF Alte Wohnung streichen: 3 "
               "(nach E)\nG Internet ummelden: 1 (nach E)\nH Wohnungsübergabe: 1 (nach F)\n"
               "Nach wie vielen Tagen ist frühestens alles erledigt? Letzte Zeile nur 'Ergebnis: <Zahl>'.",
     "checks": [("zahl", "Ergebnis", 12, 0)],
     "muster": "Längster Pfad A–B–D–E–F–H: 1+4+2+1+3+1 = 12 Tage.\nErgebnis: 12"},
    {"id": "mahnliste", "bereich": "betrieb", "stufe": "komplex",
     "prompt": "Heute ist der 07.12.2026. Alle Rechnungen haben ein Zahlungsziel von 14 Tagen ab Rechnungsdatum. Welche "
               "offenen Rechnungen sind mehr als 30 Tage überfällig (gezählt ab Fälligkeit)? Antworte nur mit JSON: "
               "mahnen (Liste der Rechnungsnummern), summe.\n\n"
               "R-101 Müller GmbH, 1.200,00 €, Rechnungsdatum 02.10.2026\nR-102 Bäckerei Ott, 340,50 €, 10.11.2026\n"
               "R-103 Kanzlei Weber, 2.150,00 €, 15.10.2026\nR-104 Autohaus Kern, 99,90 €, 01.11.2026\n"
               "R-105 Praxis Dr. Lang, 780,00 €, 20.09.2026",
     "checks": [("json", "mahnen", ["R-101", "R-103", "R-105"]), ("json", "summe", 4130, 0.01)],
     "muster": '{"mahnen": ["R-101", "R-103", "R-105"], "summe": 4130.00}'},
    {"id": "stromtarif", "bereich": "privat", "stufe": "komplex",
     "prompt": "Wir verbrauchen 2.800 kWh Strom im Jahr. Welcher Tarif ist über 2 Jahre insgesamt am günstigsten?\n"
               "Sonne: Grundpreis 12,50 €/Monat, 31,0 ct/kWh, Neukundenbonus 120 € einmalig\n"
               "Wind: Grundpreis 9,90 €/Monat, 33,5 ct/kWh, kein Bonus\n"
               "Wasser: Grundpreis 15,00 €/Monat, 29,9 ct/kWh, Neukundenbonus 60 € einmalig\n"
               "Antworte nur mit JSON: tarif, kosten_2_jahre.",
     "checks": [("json", "tarif", "Sonne"), ("json", "kosten_2_jahre", 1916, 0.05)],
     "muster": '{"tarif": "Sonne", "kosten_2_jahre": 1916.00}'},
    {"id": "mailverlauf", "bereich": "betrieb", "stufe": "komplex",
     "prompt": "Fasse den Mailverlauf für meinen Chef zusammen: zwei Abschnitte mit den Überschriften 'Entschieden' und "
               "'Offen', höchstens 120 Wörter.\n\n"
               "Mail 1 (wir, 01.12.): Wir möchten 200 Packungen Kaffeebohnen bestellen. Ihr Preis von 16,50 € pro "
               "Packung ist uns zu hoch, geht es günstiger?\n"
               "Mail 2 (Lieferant, 02.12.): Bei 200 Packungen können wir 15,50 € anbieten.\n"
               "Mail 3 (wir, 02.12.): 14,90 € und Zahlungsziel 30 Tage, dann bestellen wir sofort.\n"
               "Mail 4 (Lieferant, 03.12.): Einverstanden: 14,90 € pro Packung, Zahlungsziel 30 Tage. Ob wir in KW 3 "
               "liefern können, sagen wir Ihnen bis Freitag. Ab Januar ist Frau Yilmaz Ihre Ansprechpartnerin.\n"
               "Mail 5 (wir, 03.12.): Danke, wir warten auf Ihre Bestätigung des Liefertermins.",
     "checks": [("enthaelt", ["14,90", "14.90"]), ("enthaelt", ["200"]), ("enthaelt", ["30 Tage"]),
                ("enthaelt", ["Yilmaz"]), ("enthaelt", ["KW 3", "KW3", "Kalenderwoche 3"]),
                ("regex", r"Entschieden"), ("regex", r"Offen"), ("max_woerter", 120)],
     "muster": "Entschieden\n- 200 Packungen Kaffeebohnen zu 14,90 € pro Packung (statt 16,50 €)\n- Zahlungsziel 30 Tage"
               "\n- Ab Januar ist Frau Yilmaz Ansprechpartnerin\n\nOffen\n- Liefertermin KW 3: Der Lieferant sagt bis "
               "Freitag Bescheid"},
]


def aufgaben(sprache="de"):
    """The 30 tasks in one language; English prompts, checks and model answers come from alltag_en.py."""
    if sprache == "de":
        return [{**t, "sprache": "de"} for t in TASKS]
    from alltag_en import EN

    return [{**t, **EN[t["id"]], "sprache": "en"} for t in TASKS]


# ── grading ───────────────────────────────────────────────────────────────────

def antworttext(text):
    return re.sub(r"<think>.*?</think>", "", text or "", flags=re.S).strip()


def zahl(s, en=False):
    """'2.627,52 €' / '2,627.52' / '2627.52' / '-3,0' / 1405 → float; None if no number. en: '1,405' = 1405."""
    if isinstance(s, (int, float)) and not isinstance(s, bool):
        return float(s)
    m = re.search(r"-?\d[\d.,\s]*", str(s).replace("−", "-"))
    if not m:
        return None
    t = m.group(0).strip().replace(" ", "").rstrip(".,")
    if "," in t and "." in t:
        t = t.replace(".", "").replace(",", ".") if t.rfind(",") > t.rfind(".") else t.replace(",", "")
    elif "," in t:
        t = t.replace(",", "") if en and re.fullmatch(r"-?\d{1,3}(,\d{3})+", t) else t.replace(",", ".")
    elif t.count(".") > 1 or re.fullmatch(r"-?\d{1,3}\.\d{3}", t):
        t = t.replace(".", "")                            # 1.405 = thousands
    try:
        return float(t)
    except ValueError:
        return None


def erstes_json(text):
    dec = json.JSONDecoder()
    for m in re.finditer(r"[\[{]", text):
        try:
            return dec.raw_decode(text[m.start():])[0]
        except json.JSONDecodeError:
            continue
    return None


def _norm(s):
    return re.sub(r"\s+", " ", str(s)).strip().casefold()


def _get(obj, path):
    for key in [k for k in path.split(".") if k]:
        if isinstance(obj, dict):
            hit = next((v for k, v in obj.items() if _norm(k) == _norm(key)), None)
            if hit is None:
                return None
            obj = hit
        else:
            return None
    return obj


def _gleich(got, want, tol=None, en=False):
    if got is None:
        return False
    if isinstance(want, list):   # same length, every expected item inside one given item ("R-101 Müller GmbH")
        return (isinstance(got, list) and len(got) == len(want)
                and all(sum(_norm(w) in _norm(g) for g in got) == 1 for w in want))
    if isinstance(want, (int, float)):
        g = zahl(got, en)
        return g is not None and abs(g - want) <= (tol or 0) + 1e-9
    return _norm(want) in _norm(got)


def dienstplan(text):
    plan = erstes_json(text)
    tage = [("Mo", "Mon"), ("Di", "Tue"), ("Mi", "Wed"), ("Do", "Thu"), ("Fr", "Fri"), ("Sa", "Sat")]
    if not isinstance(plan, dict):
        return False
    zahl_schichten = defaultdict(int)
    for tag, day in tage:
        t = _get(plan, tag) or _get(plan, day)
        if not isinstance(t, dict):
            return False
        frueh = _norm(_get(t, "frueh") or _get(t, "früh") or _get(t, "early") or "")
        spaet = _norm(_get(t, "spaet") or _get(t, "spät") or _get(t, "late") or "")
        if not frueh or not spaet or frueh == spaet or "ben" == spaet:
            return False
        for name in (frueh, spaet):
            if name not in ("anna", "ben", "cem", "dana"):
                return False
            zahl_schichten[name] += 1
        if (tag == "Sa" and "anna" in (frueh, spaet)) or (tag in ("Mo", "Di") and "dana" in (frueh, spaet)):
            return False
    grenzen = {"anna": 4, "ben": 5, "cem": 3, "dana": 5}
    return all(zahl_schichten[n] <= g for n, g in grenzen.items())


PRUEFER = {"dienstplan": dienstplan}


def pruefen(check, text, en=False):
    art, *arg = check
    low = text.casefold()
    if art == "enthaelt":
        return any(a.casefold() in low for a in arg[0])
    if art == "fehlt":
        return not any(a.casefold() in low for a in arg[0])
    if art == "regex":
        return re.search(arg[0], text, re.I | re.M) is not None
    if art == "regex_nicht":
        return re.search(arg[0], text, re.I | re.M) is None
    if art == "max_woerter":
        return 0 < len(re.findall(r"\w+", text)) <= arg[0]
    if art == "stichpunkte":
        return len(re.findall(r"^\s*([-*•]|\d+[.)])\s+\S", text, re.M)) == arg[0]
    if art == "zahl":
        m = re.findall(rf"{arg[0]}\s*:[\s*€$]*(-?[\d.,\s]+)", text, re.I)   # "Result: €2,627.52"
        return bool(m) and _gleich(m[-1], arg[1], arg[2], en)
    if art == "json":
        return _gleich(_get(erstes_json(text), arg[0]), arg[1], arg[2] if len(arg) > 2 else None, en)
    if art == "json_len":
        v = _get(erstes_json(text), arg[0]) if arg[0] else erstes_json(text)
        return isinstance(v, list) and len(v) == arg[1]
    if art == "json_map":
        v = _get(erstes_json(text), arg[0]) if arg[0] else erstes_json(text)
        if not isinstance(v, list):
            return False
        got = {_norm(_get(r, arg[1])): _get(r, arg[2]) for r in v if isinstance(r, dict)}
        return all(_gleich(got.get(_norm(k)), w, None, en) for k, w in arg[3].items())
    if art == "pruefe":
        return PRUEFER[arg[0]](text)
    raise ValueError(f"unknown check {art}")


def bewerten(task, text):
    text = antworttext(text)
    ergebnisse = [pruefen(c, text, task.get("sprache") == "en") for c in task["checks"]]
    return sum(ergebnisse) / len(ergebnisse), [f"{c[0]}:{c[1] if len(c) > 1 else ''}"[:60]
                                                for c, ok in zip(task["checks"], ergebnisse) if not ok]


# ── run and report ────────────────────────────────────────────────────────────

def auswerten(paths):
    runs = defaultdict(list)
    for p in paths:
        for line in open(p, encoding="utf-8"):
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if "punkte" in r:
                runs[f"{r['label']} [{r.get('sprache', 'de')}]"].append(r)
    gruppen = [("leicht", "stufe"), ("mittel", "stufe"), ("komplex", "stufe"), ("betrieb", "bereich"),
               ("privat", "bereich")]
    print(f"{'Lauf':32}" + "".join(f"{g:>12}" for g, _ in gruppen) + f"{'gesamt':>12}{'Prüfpunkte':>12}")
    for label, rows in sorted(runs.items()):
        cols = []
        for g, feld in gruppen:
            sub = [r for r in rows if r[feld] == g]
            cols.append(f"{sum(r['bestanden'] for r in sub)}/{len(sub)}" if sub else "–")
        anteil = sum(r["punkte"] for r in rows) / len(rows)
        print(f"{label:32}" + "".join(f"{c:>12}" for c in cols)
              + f"{sum(r['bestanden'] for r in rows)}/{len(rows)}".rjust(12) + f"{anteil:>11.0%}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("label", nargs="?")
    ap.add_argument("base", nargs="?", help="OpenAI-compatible base URL, e.g. http://localhost:11434/v1")
    ap.add_argument("--auswerten", nargs="+", metavar="DATEI", help="summarise result files")
    ap.add_argument("--model", default="default_model")
    ap.add_argument("--api-key", default="")
    ap.add_argument("--think", action="store_true")
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--max-tokens", type=int, default=8192)
    ap.add_argument("--only", nargs="*", help="task ids")
    ap.add_argument("--sprache", "--lang", choices=["de", "en"], default="de", help="task language")
    ap.add_argument("--skip", default="", help="earlier output file: tasks in it are not asked again (resume)")
    a = ap.parse_args()
    if a.auswerten:
        return auswerten(a.auswerten)
    if not (a.label and a.base):
        ap.error("label and base are required (or --auswerten)")
    from bench import ask

    done = set()
    if a.skip and Path(a.skip).exists():
        done = {(r.get("label"), r.get("task"), r.get("sprache", "de"))
                for r in map(json.loads, open(a.skip)) if "punkte" in r}
    for t in aufgaben(a.sprache):
        if (a.only and t["id"] not in a.only) or (a.label, t["id"], a.sprache) in done:
            continue
        try:
            text, tokens, secs = ask(a, t["prompt"], a.temperature)
            punkte, fehlt = bewerten(t, text)
        except Exception as e:  # one failing request must not end the run
            text, tokens, secs, punkte, fehlt = f"ERROR: {e}", None, None, 0.0, ["request"]
        print(json.dumps({"label": a.label, "task": t["id"], "sprache": a.sprache, "bereich": t["bereich"], "stufe": t["stufe"],
                          "punkte": round(punkte, 3), "bestanden": punkte == 1.0, "fehlgeschlagen": fehlt,
                          "tokens": tokens, "seconds": secs, "think": a.think,
                          "tail": antworttext(text)[-400:]}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    sys.exit(main())
