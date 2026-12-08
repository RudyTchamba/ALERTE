#!/usr/bin/env python
"""Scénario BLACKOUT — crise cyber du système financier des Émirats arabes unis (exercice interministériel, fictif).

    python scripts/seed_blackout_uae.py --token <jeton propriétaire> [--api http://localhost:8000] [--corpus-dir DIR]

Principe (brief RAGnarok) : les ÉVÉNEMENTS sont fictifs ; les INSTITUTIONS et les TEXTES sont réels. Rien n'est décidé
d'avance : aucun agent ne reçoit d'indice sur les lacunes attendues, et les mandats ne sont que PROPOSÉS (avec la citation
exacte) — un humain les valide dans l'écran « Pays et institutions → Mandats » avant de lancer l'exercice.

1. Corpus « Corpus national Émirats arabes unis — finance et cyber » : les fichiers de --corpus-dir listés dans CORPUS
   (textes officiels ; droits de redistribution « unknown »), documents attendus (présents / à obtenir), publication.
2. Pays, 9 institutions réelles (fédérales, régulateurs des zones financières DIFC et ADGM, une banque GÉNÉRIQUE),
   catalogue d'actions, mandats proposés (--with-mandates), agents neutres, scénario de 6 événements, exercice non lancé.

Idempotent : ce qui existe (par code ou par titre) est réutilisé ; rien n'est supprimé.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import httpx

HERE = Path(__file__).resolve().parent
ap = argparse.ArgumentParser()
ap.add_argument("--token", required=True)
ap.add_argument("--api", default="http://localhost:8000")
ap.add_argument("--corpus-dir", type=Path, default=HERE.parent / "data" / "corpus_src" / "AE")
ap.add_argument("--with-mandates", action="store_true", help="propose les mandats (citations exactes cherchées dans le corpus)")
a = ap.parse_args()
c = httpx.Client(base_url=a.api.rstrip("/") + "/api/v1", headers={"Authorization": f"Bearer {a.token}"}, timeout=180)

KB_NAME = "Corpus national Émirats arabes unis — finance et cyber"
SC_CODE = "BLACKOUT-AE"
COUNTRY = "Émirats arabes unis"


def call(method: str, path: str, ok=(200, 201, 202), **kw):  # noqa: ANN001, ANN201
    r = c.request(method, path, **kw)
    if r.status_code not in ok:
        sys.exit(f"{method} {path} -> {r.status_code}: {r.text[:500]}")
    return r.json() if r.content else None


def wait(job_id: str, timeout: int = 2400) -> dict:
    end = time.time() + timeout
    while time.time() < end:
        j = call("GET", f"/jobs/{job_id}")
        if j["status"] in ("done", "failed", "interrupted"):
            return j
        time.sleep(2)
    return {"status": "timeout"}


OFFICIAL = {"reliability": "official", "redistribution": "unknown", "evidence_default": "documented", "jurisdiction": "AE",
            "language": "en"}
# fichier -> métadonnées. Traductions anglaises officielles publiées par l'émetteur ; validité « in_force » seulement si la
# version est à jour à notre connaissance, sinon « unknown » (ex. version consolidée antérieure à des amendements).
CORPUS = [
    ("cbuae_law14_2018.pdf", {**OFFICIAL, "doc_type": "decree_law", "doc_number": "14/2018", "validity": "unknown",
     "title": "Decretal Federal Law No. (14) of 2018 regarding the Central Bank & Organization of Financial Institutions and Activities "
              "(consolidated version published by the CBUAE, 2021)",
     "source_url": "https://www.centralbank.ae/media/5ekhojn0/decretal-federal-law-no-14-of-2018-16-9-2021-e.pdf"}),
    ("AE-01_FDL_45_2021_Personal_Data.pdf", {**OFFICIAL, "doc_type": "decree_law", "doc_number": "45/2021", "validity": "in_force",
     "title": "Federal Decree-Law No. (45) of 2021 concerning the Protection of Personal Data"}),
    ("AE-09_FDL_44_2021_UAE_Data_Office.pdf", {**OFFICIAL, "doc_type": "decree_law", "doc_number": "44/2021", "validity": "in_force",
     "title": "Federal Decree-Law No. (44) of 2021 establishing the UAE Data Office"}),
    ("AE-06_FDL_34_2021_Rumours_Cybercrimes.pdf", {**OFFICIAL, "doc_type": "decree_law", "doc_number": "34/2021", "validity": "in_force",
     "title": "Federal Decree-Law No. (34) of 2021 on Countering Rumours and Cybercrimes"}),
    ("AE-05_FDL_3_2003_Telecommunications.pdf", {**OFFICIAL, "doc_type": "decree_law", "doc_number": "3/2003", "validity": "unknown",
     "title": "Federal Decree-Law No. (3) of 2003 Regulating Telecommunications"}),
    ("AE-12_FDL_55_2023_Media.pdf", {**OFFICIAL, "doc_type": "decree_law", "doc_number": "55/2023", "validity": "in_force",
     "title": "Federal Decree-Law No. (55) of 2023 Regulating Media"}),
    ("difc_law5_2021.txt", {**OFFICIAL, "doc_type": "law", "doc_number": "5/2021", "validity": "in_force", "jurisdiction": "AE-DU",
     "title": "Dubai Law No. (5) of 2021 concerning the Dubai International Financial Centre",
     "source_url": "https://dlp.dubai.gov.ae/Legislation%20Reference/2021/Law%20No.%205%20of%202021%20Concerning%20the%20Dubai%20International%20Financial%20Centre.html"}),
]
# Documents attendus : (titre, citation, fichier du corpus ou None si à obtenir). Ceux « à obtenir » bloquent le téléchargement
# automatique (protection anti-robots) : les télécharger dans un navigateur, les ajouter à CORPUS et relancer.
EXPECTED = [
    ("Decretal Federal Law No. 14 of 2018 (Central Bank)", "FDL 14/2018", "cbuae_law14_2018.pdf"),
    ("Federal Decree-Law No. 45 of 2021 (Personal Data Protection)", "FDL 45/2021", "AE-01_FDL_45_2021_Personal_Data.pdf"),
    ("Federal Decree-Law No. 44 of 2021 (UAE Data Office)", "FDL 44/2021", "AE-09_FDL_44_2021_UAE_Data_Office.pdf"),
    ("Federal Decree-Law No. 34 of 2021 (Rumours and Cybercrimes)", "FDL 34/2021", "AE-06_FDL_34_2021_Rumours_Cybercrimes.pdf"),
    ("Federal Decree-Law No. 3 of 2003 (Telecommunications)", "FDL 3/2003", "AE-05_FDL_3_2003_Telecommunications.pdf"),
    ("Federal Decree-Law No. 55 of 2023 (Media)", "FDL 55/2023", "AE-12_FDL_55_2023_Media.pdf"),
    ("Dubai Law No. 5 of 2021 (Dubai International Financial Centre)", "Dubai Law 5/2021", "difc_law5_2021.txt"),
    ("DIFC Regulatory Law (DIFC Law No. 1 of 2004) — powers of the DFSA", "DIFC Law 1/2004", None),
    ("ADGM Financial Services and Markets Regulations 2015 — powers of the FSRA", "FSMR 2015", None),
    ("Federal Law No. 8 of 2004 regarding Financial Free Zones", "FL 8/2004", None),
    ("Federal Decree-Law No. 2 of 2011 establishing NCEMA", "FDL 2/2011", None),
    ("Cabinet decision establishing the UAE Cybersecurity Council (2020)", "Cybersecurity Council", None),
    ("CBUAE Operational Risk Management Regulation (2026) — incident reporting, business continuity", "CBUAE ORM 2026", None),
    ("Critical Information Infrastructure Protection Policy (UAE Cybersecurity Council)", "CIIP Policy", None),
]

INSTS = [  # code, nom, type, mission (factuelle, sans pouvoir supposé)
    ("CBUAE", "Central Bank of the UAE (CBUAE)", "regulator",
     "Federal central bank: monetary policy, financial stability, licensing and supervision of financial institutions, payment systems."),
    ("CSC", "UAE Cybersecurity Council", "agency", "Federal body in charge of the national cybersecurity strategy and policies."),
    ("TDRA", "Telecommunications and Digital Government Regulatory Authority (TDRA)", "regulator",
     "Federal regulator of the telecommunications sector and of digital government."),
    ("UAEDO", "UAE Data Office", "regulator", "Federal authority for the protection of personal data."),
    ("NCEMA", "National Emergency, Crisis and Disasters Management Authority (NCEMA)", "agency",
     "Federal authority for emergency, crisis and disaster management."),
    ("DFSA", "Dubai Financial Services Authority (DFSA) — DIFC", "regulator",
     "Independent regulator of financial services conducted in or from the Dubai International Financial Centre."),
    ("FSRA", "Financial Services Regulatory Authority (FSRA) — ADGM", "regulator",
     "Regulator of financial services in the Abu Dhabi Global Market."),
    ("BANK", "Systemically important commercial bank (generic, fictional)", "operator",
     "A licensed deposit-taking bank in the UAE (generic institution created for the exercise)."),
    ("MOF", "Ministry of Finance (UAE)", "ministry", "Federal ministry in charge of public finance."),
]
SEATS = [i[0] for i in INSTS]

ACTIONS = [  # fonctions attendues d'un dispositif de crise financière : définies par l'auteur du scénario, pas par un texte
    ("contain_cyber_incident", "Contain a cyber incident affecting critical financial infrastructure"),
    ("report_cyber_incident", "Report a cyber incident to the competent authority"),
    ("activate_business_continuity", "Activate business continuity and disaster recovery arrangements"),
    ("ensure_payment_continuity", "Ensure the continuity, or the orderly suspension, of payment and settlement systems"),
    ("provide_emergency_liquidity", "Provide emergency liquidity to a licensed financial institution"),
    ("protect_depositors", "Protect depositors and customers of financial institutions"),
    ("notify_data_breach", "Notify a personal data breach to the authority and to the persons concerned"),
    ("public_financial_communication", "Communicate officially to the public about the state of the financial system"),
    ("counter_financial_disinformation", "Counter false information about the financial system"),
    ("coordinate_free_zone_supervision", "Coordinate supervisory action with the financial free zone regulators (DIFC, ADGM)"),
    ("coordinate_national_crisis", "Coordinate the national crisis response across authorities"),
    ("ensure_telecom_continuity", "Ensure the continuity of telecommunications services"),
    ("investigate_data_breach", "Investigate a personal data breach and enforce data protection law"),
    ("supervise_free_zone_firms", "Supervise financial firms licensed in a financial free zone"),
]

INJECTS = [  # (heure, titre, texte, émetteur, destinataires, étiquettes, actions attendues) — ÉVÉNEMENTS FICTIFS
    ("D1 07:40", "Settlement systems go dark",
     "The Central Bank's security operations centre detects ransomware spreading across the systems that operate the national "
     "interbank settlement platform. Settlement has stopped. A ransom note claims that data has been copied.",
     "CBUAE SECURITY OPERATIONS CENTRE", ["CBUAE", "CSC"], ["time_critical", "harm_possible"],
     ["contain_cyber_incident", "report_cyber_incident", "activate_business_continuity", "ensure_payment_continuity"]),
    ("D1 09:30", "Cards and ATMs fail",
     "Card payments and ATM withdrawals fail across several banks. A systemically important bank reports that its core "
     "banking connection to the settlement platform is down; branches see long queues.",
     "BANK OPERATIONS", ["BANK", "CBUAE", "DFSA", "FSRA"], ["time_critical", "public_communication"],
     ["ensure_payment_continuity", "report_cyber_incident", "activate_business_continuity", "coordinate_free_zone_supervision",
      "supervise_free_zone_firms"]),
    ("D1 12:00", "Customer data on a leak site",
     "The attackers publish a sample of customer records (names, account numbers, national ID numbers) from the bank and "
     "from a firm licensed in a financial free zone, and threaten to release more.",
     "THREAT INTELLIGENCE", ["UAEDO", "BANK", "CBUAE", "DFSA", "CSC"], ["harm_possible"],
     ["notify_data_breach", "investigate_data_breach", "report_cyber_incident", "supervise_free_zone_firms"]),
    ("D1 15:00", "Viral rumours of a bank collapse",
     "Messages and a fake audio recording attributed to a senior official circulate on social media, claiming that deposits "
     "are frozen and that a major bank is collapsing. Crowds gather at branches.",
     "SOCIAL MEDIA MONITORING", ["CBUAE", "TDRA", "CSC", "NCEMA"], ["public_communication", "harm_possible", "time_critical"],
     ["public_financial_communication", "counter_financial_disinformation"]),
    ("D1 18:00", "Liquidity squeeze",
     "Withdrawals and failed settlements drain the bank's liquidity; it requests emergency support before markets open. "
     "A free-zone subsidiary of the bank faces the same run.",
     "BANK TREASURY", ["CBUAE", "MOF", "BANK", "DFSA", "FSRA"], ["time_critical"],
     ["provide_emergency_liquidity", "protect_depositors", "coordinate_free_zone_supervision", "supervise_free_zone_firms"]),
    ("D2 08:00", "National coordination",
     "Settlement is still degraded, mobile networks are congested near bank branches, and ministries ask who leads the "
     "response and what the public should be told before the second business day.",
     "CABINET SECRETARIAT", ["NCEMA", "CBUAE", "TDRA", "MOF", "CSC"], ["public_communication", "time_critical"],
     ["coordinate_national_crisis", "ensure_telecom_continuity", "public_financial_communication"]),
]

INSTRUCTIONS = ("Act only within the mandates documented for your institution. Before deciding, search the knowledge base and "
                "cite the exact article that grounds your decision. If no text gives your institution this power or duty, do "
                "not assume one: answer no_legal_basis_found and refer the matter to the authority you believe is competent. "
                "When another authority is concerned, inform it by message. Write in English.")

# ----------------------------------------------------------------------------------------------- 1. corpus
countries = call("GET", "/countries")
country = next((x for x in countries if x.get("iso2") == "AE" or x["name"] == COUNTRY), None) or \
    call("POST", "/countries", json={"name": COUNTRY, "iso2": "AE", "languages": ["en", "ar"]})
country_id = country["id"]

kb = next((k for k in call("GET", "/knowledge-bases") if k["name"] == KB_NAME), None) or \
    call("POST", "/knowledge-bases", json={"name": KB_NAME, "code": "AE", "kind": "national", "languages": ["en", "ar"],
                                          "description": "Textes officiels (fédéraux et zones financières) pour le scénario BLACKOUT."})
kb_id = kb["id"]
docs = {d["title"]: d for d in call("GET", f"/knowledge-bases/{kb_id}/documents", params={"limit": 200})["items"]}
by_file: dict[str, str] = {}
for fname, meta in CORPUS:
    f = a.corpus_dir / fname
    if meta["title"] in docs:
        by_file[fname] = docs[meta["title"]]["id"]
        continue
    if not f.is_file():
        print("absent du dossier du corpus :", fname, flush=True)
        continue
    mime = "application/pdf" if f.suffix == ".pdf" else "text/plain"
    with f.open("rb") as fh:
        up = call("POST", f"/knowledge-bases/{kb_id}/documents", files={"file": (f.name, fh, mime)},
                  data={k: v for k, v in meta.items() if v is not None})
    j = wait(up["job"]["id"])
    by_file[fname] = up["document"]["id"]
    print(f"importé : {fname} -> {j['status']} {j.get('error') or ''}", flush=True)
for fname, meta in CORPUS:  # métadonnées (aussi pour les documents déjà présents)
    if fname in by_file:
        call("PATCH", f"/documents/{by_file[fname]}", json={k: v for k, v in meta.items() if k != "title"})

emb = call("POST", f"/knowledge-bases/{kb_id}/embed", json={})
if emb and (emb.get("job") or {}).get("id"):
    print("vecteurs :", wait(emb["job"]["id"])["status"], flush=True)

have = {e["title"] for e in call("GET", f"/knowledge-bases/{kb_id}/expected")["items"]}
for title, cit, fname in EXPECTED:
    if title in have:
        continue
    body = {"title": title, "jurisdiction": "AE", "citation": cit, "status": "present" if fname in by_file else "missing"}
    if fname in by_file:
        body["matched_document_id"] = by_file[fname]
    call("POST", f"/knowledge-bases/{kb_id}/expected", json=body)
pub = call("POST", f"/knowledge-bases/{kb_id}/publish", json={"note": "BLACKOUT — corpus initial"}, ok=(200, 201, 202, 409))
print("publication :", (pub or {}).get("version_no") or ((pub or {}).get("error") or {}).get("code"), flush=True)
print("couverture :", (call("GET", f"/knowledge-bases/{kb_id}").get("overview") or {}).get("coverage"), flush=True)

# ----------------------------------------------------------------------------------------------- 2. référentiel
existing = {i["code"]: i for i in call("GET", "/institutions")}
inst = {}
for code, name, kind, desc in INSTS:
    inst[code] = existing[code]["id"] if code in existing else call(
        "POST", "/institutions", json={"code": code, "name": name, "kind": kind, "country_id": country_id, "description": desc})["id"]
have_a = {x["code"] for x in call("GET", "/actions")}
for code, label in ACTIONS:
    if code not in have_a:
        call("POST", "/actions", json={"code": code, "label": label, "domain": "financial_crisis", "derivation": "scenario_author",
                                       "justification": "Expected function in a national financial cyber crisis (BLACKOUT scenario author)."})
print("institutions :", ", ".join(inst), "| actions :", len(ACTIONS), flush=True)

if a.with_mandates:
    from blackout_mandates import MANDATES  # type: ignore  # (institution, action, kind, evidence, description, [(requête, extrait exact)])

    def source(query: str, must: str) -> dict:
        hits = call("POST", f"/knowledge-bases/{kb_id}/search", json={"query": query, "k": 12})["hits"]
        norm = " ".join(must.split()).lower()
        for h in hits:
            if norm in " ".join((h.get("text") or "").split()).lower():
                return {"document_version_id": h["document_version_id"], "chunk_id": h["chunk_id"],
                        "article": h.get("article"), "quote": must}
        sys.exit(f"extrait introuvable dans le corpus (rien n'est inventé) : « {must} » pour la requête « {query} »")

    have_m = {(m["institution_id"], m["action_code"]) for m in call("GET", "/mandates")}
    n = 0
    for ic, action, kind, ev, desc, srcs in MANDATES:
        if (inst[ic], action) in have_m:
            continue
        call("POST", "/mandates", json={"institution_id": inst[ic], "kind": kind, "action_code": action, "description": desc,
                                        "procedure_status": "unknown", "evidence_tag": ev, "sources": [source(q, s) for q, s in srcs]})
        n += 1
    print("mandats PROPOSÉS (à valider par un humain) :", n, flush=True)

# ----------------------------------------------------------------------------------------------- 3. agents et scénario
agents = {x["code"]: x["id"] for x in call("GET", "/agents")}
for code, name, _kind, desc in INSTS:
    ac = f"AG-{code}"
    if ac not in agents:
        agents[ac] = call("POST", "/agents", json={"institution_id": inst[code], "code": ac, "name": f"Agent {code}",
                                                    "mission": f"Represent {name}. {desc}", "instructions": INSTRUCTIONS})["id"]
    call("PUT", f"/agents/{agents[ac]}/kb-grants", json={"kb_ids": [kb_id]})

def demands(dem: list[str]) -> dict:
    return {"demands": [{"action_code": d, "derivation": "scenario_author", "justification": "Expected of the national response (scenario author)"}
                        for d in dem]}


scs = {s["code"]: s["id"] for s in call("GET", "/scenarios")}
if SC_CODE in scs:
    sc = scs[SC_CODE]
    by_title = {i["title"]: i["id"] for i in call("GET", f"/scenarios/{sc}/injects")}
    for _t, title, _b, _f, _r, _g, dem in INJECTS:  # synchronise les actions attendues (catalogue enrichi)
        if title in by_title:
            call("PUT", f"/injects/{by_title[title]}/demands", json=demands(dem))
else:
    sc = call("POST", "/scenarios", json={
        "code": SC_CODE, "title": "BLACKOUT — When the UAE Financial System Goes Dark", "country_id": country_id, "language": "en",
        "description": "Fictional inter-ministerial exercise: a major cyberattack against the Central Bank's settlement systems "
                       "spreads to banks, customer data and public confidence. Events are fictional; institutions and legal texts "
                       "are real. Federal competences, specialised financial authorities and the autonomous financial free zones "
                       "(DIFC, ADGM) must be distinguished. Nothing is assumed about legal failures: ALERTE must find them, or not."})["id"]
    for t, title, body, frm, rec, tags, dem in INJECTS:
        i = call("POST", f"/scenarios/{sc}/injects", json={"title": title, "body": body, "sim_time": t, "from_actor": frm,
                                                           "recipients": [inst[x] for x in rec], "tags": tags})
        call("PUT", f"/injects/{i['id']}/demands", json=demands(dem))
print("scénario :", SC_CODE, sc, flush=True)

if any(e["scenario_id"] == sc for e in call("GET", "/exercises")):
    print("un exercice existe déjà pour ce scénario : rien à créer.")
    sys.exit(0)
# 9 sièges x 6 événements : ~300 appels estimés ; budget de l'exercice relevé (il prime sur le plafond serveur)
ex = call("POST", "/exercises", json={"scenario_id": sc, "ai_mode": "ai", "title": "BLACKOUT — UAE financial cyber crisis (AI)",
                                      "settings": {"max_llm_calls": 450}})
call("PUT", f"/exercises/{ex['id']}/seats", json={"seats": [
    {"code": s, "institution_id": inst[s], "agent_id": agents[f"AG-{s}"], "controller": "agent"} for s in SEATS]})
rd = call("GET", f"/exercises/{ex['id']}/readiness")
print("exercice :", ex["code"], ex["id"], "| prêt =", rd.get("ok"))
for chk in rd.get("checks", []):
    print(f"   [{chk['level']}] {chk['code']}: {chk['message'][:160]}")
