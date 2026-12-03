# Cameroon mandate sources — reading the PDFs and verification

Date: 2026-11-24. Purpose: to find, **in the documents themselves**, which text grants (or does not grant) each of the 14 powers/duties of the register `CM-L01…CM-L15`, so as to link only real sources and not distort the mandate table.

**Nothing was modified in your data**: neither the knowledge base, nor the mandates, nor the register. The PDFs were read by text extraction (and by OCR for the two scans), in a temporary folder; no re-ingestion and no embedding computation was launched. This document is a **proposal** that you apply or not in the interface (button **Sources** of each mandate).

## 1. What was read, and what was not

* **17 documents** `CM-01…CM-18` (there is no `CM-06`), not 15: all 17 were opened and identified; **the decisive texts were read in full or article by article**: decree 98/031 (the real version), law 86/016, law 2024/017 (OCR, articles 9, 15, 22, 32, 53, 54), law 2010/012 (art. 7, 48), law 90/047 (art. 5), decree 2005/124 (art. 58), PNC (institutional sections), IFRC (CM-12: institutional section).
* **The large reports** (CM-18: 202 pages; CM-13: 66 pages; CM-11: 123 pages; CM-02: 42 pages) were **searched with targeted keywords** (civil protection, alert, emergency, operator, evacuation, notification, meteorology…), **not read page by page**. A provision that uses none of these words may have escaped me.
* **Language**: OCR of CM-01 and CM-07 with the English model (no French model installed): accents are lost and a few words are distorted; the articles cited were re-read on the OCR text and match the numbering of the law.
* The page numbers below are those of the **PDF**: the application's knowledge base **does not record pages** (empty field); it gives the **article** when there is one.

## 2. Important warning: the corpus contains errors

Real identity of each document, noted from the PDF, compared with its title in the base:

| Doc | Title displayed in your base | Real content of the PDF | Remark |
|---|---|---|---|
| **CM-07** | « Décret 98/031 … plans d'urgence » | **"Cameroon report on the International Decade for Natural Disaster Reduction (IDNDR)"**, 4-page scan | **Wrong file.** The real decree (13 articles, 4 pages) exists in `alerte-platform/backend/scripts/corpus_fixes/CM-07_Decree_No_98-031…pdf`; the base has **no** chunk of the decree (0 occurrences of « plan d'urgence ») |
| CM-08 | « Décret 2005/124 sur les télécommunications d'urgence (cité par l'IFRC) » | **Decree 2005/124 of 15 April 2005 on the organisation of the Ministry of Posts and Telecommunications** (48 pages) | wrong title; valuable content (art. 58) |
| CM-13 | « Modèle de loi GRC de l'IFRC » | **IFRC mapping of the legal frameworks for risk management** of Cameroon (66 pages) | wrong title; **secondary** source |
| CM-14 | « Stratégie nationale d'IA (SNIA), MINPOSTEL, officiel » | **press article** (Investir au Cameroun) | unofficial; no mandate |
| CM-17 | « Gavi, le choléra au Cameroun » | **World Bank Environmental and Social Commitment Plan** (Health Security Programme, MoPH) | wrong title; no mandate |
| CM-12 | IFRC report 2021 | correct; but the document itself says: "draft … should not be considered authoritative" | secondary |
| CM-01, CM-07, CM-09 | — | **scans** (CM-01: 24 pp.; CM-09: Journal officiel, noisy text layer) | extraction quality to be monitored |
| CM-05 | law 86/016 | correct, **2 pages**, copied from CamerLex (not the Journal officiel) | complete but second-hand |
| CM-02, 03, 04, 10, 11, 15, 16, 18 | consistent | consistent | — |

The team already has a script that corrects these defects in its own workspace (`scripts/fix_cameroon_kb.py`): **it was not applied to your base**. As long as CM-07 contains the IDNDR report, **no mandate can be based on decree 98/031**. Safe procedure: in **Knowledge bases → Cameroun → document CM-07 → Upload a new version** with the real PDF (the old version stays in the history), then republish the base. This is a modification of your data: I did not make it without your agreement.

## 3. Verdict mandate by mandate

Legend: **GROUNDED** (a text read says so) · **PARTIAL** (the text supports part of it, or another institution) · **NOT GROUNDED as written** (the text says something else, or nothing) · **NO SOURCE** (nothing in the 17 documents). This is **not** a legal conclusion: the absence of a text in the corpus is not the absence of a mandate.

| Ref. | Institution · action | Verdict | Best source (your application's base) | What the text says | To do |
|---|---|---|---|---|---|
| **CM-L01** | DPC · *lead* · coordinate the response | **GROUNDED (official, second-hand)** | **CM-10** (PNC) p. 6 — passage « Direction de la Protection Civile (DPC) … chargée … de la coordination des moyens mis en œuvre pour la protection civile, notamment les secours, le sauvetage, la logistique, l'utilisation des forces supplétives et auxiliaires » | almost word for word the description of the mandate | **Validate** with this source. Caveat: "lead" is written nowhere; the CNPC has the same coordination (see L02) → consider `power` rather than `lead` |
| **CM-L02** | COORD · power · coordinate / propose measures | **PARTIAL** | **CM-05** art. 3 (p. 1): the Conseil national de la protection civile exists and assists the President, « composition et attributions fixées par décret »; **CM-12** p. 2 (IFRC, summary of decree 96/054 art. 1, 4, 6): « propose les mesures préventives… coordonne les moyens… peut se constituer en cellule de crise » | the **existence** is proved by the law; the **powers** come only from a secondary source (decree 96/054 is not in the corpus) | Validate only by accepting the "inferred" status; **obtain decree 96/054** |
| **CM-L03** | DPC · duty · decide to alert the population ("after activation of the plans, decree 98/031") | **PARTIAL — attribution to be corrected** | decree 98/031 art. 3(3) (real decree, p. 1): the action of the **competent authority** includes « la diffusion de l'alerte … l'information du public »; **CM-10** p. 27: « Diffusion de l'alerte (**Autorités administratives, DPC**) » | the competent authority is the **prefect, the governor or the Secretary General of the Presidency** (art. 3(1)), not the DPC; the DPC appears alongside the administrative authorities in the PNC | Correct the description or add the administrative authorities; source it on **CM-10 p. 27** pending the real decree |
| **CM-L04** | DPC · power · activate the emergency plan | **NOT GROUNDED as written (bias)** | decree 98/031 art. 3(1): « le déclenchement du plan d'urgence … se fait par le **préfet** au niveau du département ; par le **gouverneur** au niveau de la province ; par le **secrétaire général de la Présidence** au niveau national » | the power to trigger is **not** given to the DPC | **Do not validate for the DPC.** Leave "proposed" or reassign (see §4) |
| **CM-L05** | DPC · power · evacuate an area ("the administrative authorities order") | **NOT GROUNDED as written** | **CM-13** p. 28: « il ne semble pas y avoir de procédure d'évacuation dans le PNC ou la législation »; **CM-09** art. 5(4) (p. 3): *under a declared state of emergency*, the administrative authorities may « instituer des zones de protection ou de sécurité où le séjour des personnes est réglementé » | no ordinary-law text grants a power to evacuate; the apparent power exists only under a state of emergency, and rests with the administrative authorities | Leave "proposed" (inferred); do not assign it to the DPC |
| **CM-L06** | MET · duty · issue weather/flood alerts | **NO SOURCE** | none. The PNC (p. 32) mentions the meteorology directorate only as a **data provider** | the decree organising the meteorological service is not in the corpus | Leave "proposed / assumed"; **obtain the text**; do not conclude there is a legal gap |
| **CM-L07** | ONR · power · weather/flood alert ("collects and disseminates information, order 037/PM") | **PARTIAL** | **CM-10** p. 32: « l'ONR est l'organe central en charge de la gestion de l'information sur les aléas et les menaces »; p. 6 cites order 037/PM; p. 27: chain collection → analysis → storage → **dissemination** | supports the management of risk information, **not** "issue the weather alert"; the PNC (2011) says the ONR is « créé mais non encore totalement opérationnel » | Validate only the "risk information" part; the action `issue_weather_warning` is too broad |
| **CM-L09** | OPS · power · send mass alerts | **NOT GROUNDED as written** | **CM-02** art. 9, 10, 28 (p. 11-12, 17): « acheminement gratuit des communications électroniques d'urgence » (licence condition); **CM-08** art. 58 (p. 36): the ministry's emergency telecommunications service « définit le rôle des opérateurs dans les télécommunications d'urgence » and takes part in coordinating the « services d'alerte au public » | no provision gives operators the power or the duty to **broadcast public alerts**; their role is still "to be defined" | Leave "proposed": this is consistent with the absence of any power of constraint over operators (no L08). "Can technically send SMS" is a technical fact, not a legal power |
| **CM-L10** | ANTIC · power · block a false alert | **PARTIAL** | **CM-04** art. 7(2) (p. 9): the Agency « assure … la régulation, le contrôle et le suivi des activités liées à la sécurité des systèmes d'information et des réseaux… », « veille technologique et émet des alertes et recommandations »; art. 48(2) (p. 18): « l'émission de messages électroniques en usurpant l'identité d'autrui est interdite » | **security supervision** is grounded; the power to **block** is not | Validate with art. 7, specifying in the description "security control and alert", without "blocking" |
| **CM-L11** | CTD · power · act on a local alert | **GROUNDED (primary text) for prevention and intervention** | **CM-11** art. 157 (p. 38): « élaboration et mise en œuvre des plans communaux spécifiques de prévention des risques et d'intervention d'urgence en cas de catastrophes »; art. 218 d) (p. 55): prevention and intervention in case of « fléaux calamiteux, tels que les incendies, les **inondations** … les maladies épidémiques », with recourse to the State representative | "receive the alerts transmitted" is not written | **Validate** with art. 218 d) (and art. 157); reword as "prevention and intervention" |
| **CM-L12** | MINSANTE · duty · cholera: detect, assess, notify | **PARTIAL** | **GL-17** (IHR 2005, GL base) art. 5 and 6 (p. 8): each **State Party** develops detection capacities and « notifie à l'OMS … dans les 24 heures »; **CM-18** p. 26: the MINSANTE plan « résulte de la volonté de s'arrimer aux exigences du RSI 2005 » | the obligation rests on **the State**; its exercise by MINSANTE emerges only from its own plan (the MINSANTE organisation decree, 2002/209, is not in the corpus) | Validate with **GL-17 art. 6 + CM-18 p. 26**, keeping "inferred" |
| **CM-L13** | DPA · duty · enforce law 2024/017 | **GROUNDED (primary)** | **CM-01** art. 53 (p. 19): the Authority is « un organisme public indépendant chargé … de veiller à l'application de la présente loi… de délivrer les autorisations… de traiter les réclamations… et enquêter »; art. 54 (p. 19-20): formal notice, injunction with penalty, suspension, withdrawal of authorisation | "audit" is not written word for word | **Validate** with art. 53 (+ art. 54) |
| **CM-L14** | OPS · duty · secure data and respect consent | **GROUNDED (primary, general scope)** | **CM-01** art. 22(2) (p. 10): technical and organisational protection measures (encryption, restricted access); art. 15 (p. 8); art. 9 (p. 7): prior consent | the law targets **any** data controller / processor; operators are not named (inference) | **Validate** with art. 22; "inferred" status for the operator's capacity as data controller |
| **CM-L15** | DPA · power · authorise transfer abroad | **GROUNDED (primary)** | **CM-01** art. 32(1) (p. 13): « le transfert de données à caractère personnel vers un État étranger… est subordonné à l'obtention d'une autorisation préalable délivrée par l'Autorité » | exact | **Validate** (at the counterfactual step of the guide) |

**Summary**: 5 grounded (L01, L11, L13, L14, L15), 5 partial (L02, L03, L07, L10, L12), 3 not grounded as written (L04, L05, L09), 1 without source (L06).

## 4. Biases detected in the mandate table

1. **Powers attributed to the DPC that the text gives to others**: triggering the emergency plan (L04) and deciding/broadcasting the alert (L03) belong, in decree 98/031 art. 3, to the **prefect, the governor or the Secretary General of the Presidency**. None of these institutions is in your register (11 institutions): the table overrates the DPC. *(The institutions "Governor" etc. exist in the team's workspace, not in yours.)*
2. **Omitted institution: ART / MINPOSTEL**: decree 2005/124 art. 58 gives it the « participation à la coordination de la prestation des services d'alerte au public » and the definition of the operators' role. Your register has **no mandate for ART**: a candidate to add (CM-08 p. 36).
3. **Two bodies merged under "COORD"**: the **Conseil national de la protection civile** (law 86/016 art. 3; decree 96/054) and the **Comité national de crise** (decree 98/031 art. 4-7, chaired by the Secretary General of the Presidency, composed of ministers including the Minister of Health) are two distinct bodies.
4. **Real overlap**: the CNPC (L02) and the DPC (L01) "coordinate the means … rescue, salvage, logistics, auxiliary forces": it is rule G2 (overlapping powers) that should flag this, not a "lead" set without a text.
5. **"Duty" mandates that are in reality obligations of the State** (L12) or **real gaps in the corpus** (L06, L09): to keep as "proposed" rather than forcing a source.
6. **Wrong document base**: as long as CM-07 is the IDNDR report, any link to "the decree" would be false (see §2).

## 5. Missing primary texts (to obtain before concluding)

| Text | For which mandate | Why |
|---|---|---|
| **Decree 98/031** (the real one, 13 articles) — **already available** in `scripts/corpus_fixes/` | L03, L04 | replace CM-07 |
| Decree **96/054** of 12 March 1996 (composition and powers of the CNPC) | L02 | first-hand powers |
| Order **037/PM** of 9 March 2003 (Observatoire national des risques) | L07 | powers of the ONR |
| Decree **2005/103** (organisation of the MINATD) / **98/147** | L01 | status of the DPC |
| Decree organising the **national meteorology** service | L06 | no text in the corpus |
| Decree **2002/209** (organisation of the MINSANTE) | L12 | role of the ministry |
| Framework for broadcasting alerts to operators (order/specifications) | L09 | role "to be defined" (CM-08 art. 58) |

CM-15 (official statement of Cameroon to the UN, p. 3-4) **lists** decrees 96/054, 98/031, 98/147, order 037/PM and the creation of the DPC in 1995-96: this is official proof of their **existence**, not of their **content**.

## 6. How to apply it in the interface (verified queries)

> **Update 2026-11-24 (corpus rebuilt from the PDFs)**: the queries below were **re-verified on the rebuilt base** (lexical search, `knowledge_bases/` — see `docs/knowledge-base/`). All give the expected passage at **rank 1**, except L07 (rank 2). **CM-01 · Article 53**: OCR read "ARTICLE §3"; the passage is therefore in a chunk **without an article number** that begins with « TITRE V DE L'AUTORITE DE PROTECTION DES DONNEES… » (the pipeline now flags this defect: "article sequence interrupted"). The base names are now "Cameroun" and "Références globales et internationales".

**Why the search "found nothing"**: the **Sources** window was pre-filled with the mandate's **English description**, while the Cameroonian texts are in **French**; the search is lexical (exact words, no translation). Test on your data: with this pre-filled text, only `CM-L15` brought back the right article (CM-01 art. 32, 2nd result); the 8 other targets were absent from the top 5 results. **Fixed**: the field is now empty, with a hint "search with French words from the text", a message when nothing is found, and 8 results instead of 5.

For each mandate: **Countries & institutions → Mandate registry → row (column Ref.) → Sources**, base **Cameroun** (except L12a: **Global practices**), enter the query, run the search, then **Use as source** on the indicated result. Each query was **tested on the application's search API** (rank 1 = first result).

| Ref. | Query to enter (tested) | Result to choose (rank 1) | How to recognise it |
|---|---|---|---|
| L01 | `Direction de la Protection Civile coordination des moyens` | **CM-10** (no article) | text « … de la coordination des moyens mis en œuvre pour la protection civile, notamment les secours, le sauvetage, la logistique… » |
| L02 | `Conseil National de la Protection Civile` | **CM-05 · Article 3** | « Dans exercice de ces prérogatives, le Président de la République est assisté d'un Conseil National de la Protection Civile… » (the CM-12 passage is hard to bring up: link only article 3) |
| L03 | `diffusion de l'alerte autorités administratives DPC` | **CM-10** (no article) | « Activation du système d'alerte — Diffusion de l'alerte (Autorités administratives, DPC) » |
| L07 | `Observatoire National des Risques organe central gestion de l'information` | **CM-10** (no article) | « l'Observatoire National des Risques (ONR) est l'organe central en charge de la gestion de l'information… » |
| L10 | `Agence Nationale des Technologies de l'Information régulation activités de sécurité électronique` | **CM-04 · Article 7** | « L'Agence Nationale des Technologies de l'Information et de la Communication… est chargée de la régulation des activités de sécurité électronique » |
| L11 | `fléaux calamiteux incendies inondations` | **CM-11 · ARTICLE 218** | « La police municipale a pour objet d'assurer le bon ordre, la sûreté… » |
| L12 (1) | `Article 6 Notification État Partie 24 heures` (base **Global practices**, to be published first) | **GL-17 · Article 6** | « Chaque État Partie … notifie à l'OMS … dans les 24 heures » |
| L12 (2) | `arrimer exigences Règlement Sanitaire International Stratégie Sectorielle de la Santé` | **CM-18** (no article) | « … s'arrimer aux exigences du Règlement Sanitaire International (RSI) 2005 » |
| L13 | `veiller à l'application de la présente loi délivrer les autorisations réclamations` | **CM-01, chunk without article number** (Article 53: "ARTICLE §3" by OCR) | « TITRE V DE L'AUTORITE DE PROTECTION… L'Autorité de protection des données… est un organisme public indépendant chargé… » |
| L14 | `violation des données informer sans délai Autorité mesures de protection techniques` | **CM-01 · ARTICLE 22** | « Dès connaissance de toute violation… est tenu d'informer sans délai l'Autorité » |
| L15 | `transfert de données à caractère personnel vers un État étranger autorisation préalable` | **CM-01 · ARTICLE 32** | « Le transfert de données … vers un État étranger… est subordonné à l'obtention d'une autorisation préalable » |

Tips: a passage **without an article** (CM-10, CM-18) is recognised by its text, not by a label; **always check the text of the result before clicking**; scanned texts (CM-01) have words damaged by OCR, hence short queries made of whole words; if nothing comes out, remove a word. Results verified on the **copy of your data** made on 2026-11-24; if you have republished the base since, the ranks may change.

**Link nothing** for L04, L05, L06, L09: leave them "proposed". For the registry review: leave "unreviewed" (no registry is complete: only 5 mandates out of 14 are solidly grounded).

## 7. Decisions that are yours to make

1. Replace CM-07 with the real decree 98/031 (new version of the document, republication of the base)? — I recommend yes; it is the condition for grounding L03/L04.
2. Add to the register the institutions "Prefect", "Governor", "Secretariat General of the Presidency" (and a mandate for ART/MINPOSTEL) or reword L03/L04? — this changes the table, hence the scenario and the gaps; to be decided.
3. Correct the titles/reliability ratings of CM-08, CM-13, CM-14, CM-17 (the team's script does it)?
4. Reword the descriptions of L03, L07, L10, L11 so that they do not say more than the text?

I can prepare these changes all at once, **on a copy** of your data first, so that you see the effect on the gaps before touching the original.
