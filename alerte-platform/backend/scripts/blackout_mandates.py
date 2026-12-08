"""Mandats PROPOSÉS pour le scénario BLACKOUT (Émirats arabes unis), chacun fondé sur un extrait EXACT du corpus.

(institution, action, nature, preuve, description, [(requête de recherche, extrait exact attendu dans le passage)])

Règles : seulement ce qu'un texte du corpus dit ; « inferred » quand l'action n'est pas nommée telle quelle ; aucun mandat pour
une institution dont le texte fondateur n'est pas dans le corpus (TDRA en situation d'urgence, Cybersecurity Council, NCEMA,
FSRA, ministère des Finances) : c'est à l'exercice de montrer si cela pose problème, pas à nous de le supposer.
Un humain valide (ou rejette) chaque mandat avant de lancer l'exercice.
"""
MANDATES = [
    ("CBUAE", "ensure_payment_continuity", "lead", "documented",
     "Regulates, oversees and maintains the soundness of the financial infrastructure systems, including payment systems.",
     [("Central Bank functions regulate oversee Financial Infrastructure Systems payment",
       "Regulate, develop, oversee and maintain soundness of the Financial Infrastructure Systems in the State, including electronic payment systems"),
      ("Oversight of Systems Central Bank shall solely undertake oversight",
       "The Central Bank shall solely undertake oversight over operations of systems, which it licenses and shall ensure their soundness")]),
    ("CBUAE", "provide_emergency_liquidity", "power", "documented",
     "May lend to a deposit-taking institution exposed to liquidity pressures or subject to crisis management procedures.",
     [("Protection of Licensed Financial Institutions liquidity pressures crisis management loans",
       "is exposed to liquidity pressures or is subject to crisis management procedures, may provide loans to that establishment")]),
    ("CBUAE", "protect_depositors", "duty", "inferred",
     "Takes the measures it deems appropriate to maintain the operations of deposit-taking institutions.",
     [("Protection of Licensed Financial Institutions measures maintain conduct of operations",
       "The Central Bank shall take all measures it deems appropriate to maintain conduct of operations of deposit-taking Licensed Financial Institutions")]),
    ("CBUAE", "coordinate_free_zone_supervision", "coordination", "documented",
     "Exercises its powers over licensed institutions in the financial free zones in coordination with the concerned regulators.",
     [("Cooperation with Local and International Authorities Financial Free Zones",
       "exercise its powers on Licensed Financial Institutions operating outside the State or in Financial Free Zones"),
      ("Examination of entities operating in Financial Free Zones supervisory authorities",
       "in cooperation and coordination with the supervisory authorities of the concerned Financial Free Zone")]),
    ("DFSA", "supervise_free_zone_firms", "power", "documented",
     "Solely responsible for regulating financial services in the DIFC.",
     [("Dubai Financial Services Authority solely responsible for regulating Financial Services in the DIFC",
       "The DFSA is solely responsible for regulating Financial Services and Ancillary Services in the DIFC")]),
    ("BANK", "notify_data_breach", "duty", "documented",
     "As a controller of personal data, notifies the Data Office of a personal data breach.",
     [("controller shall notify the Data Office of personal data breach",
       "notify the Bureau of such breach or violation")]),
    ("UAEDO", "investigate_data_breach", "power", "documented",
     "Controls the application of federal data protection legislation and conducts investigations.",
     [("competences of the UAE Data Office control investigations",
       "Implement control over the application of federal legislation regulating Data Protection and conduct the necessary investigations")]),
]
