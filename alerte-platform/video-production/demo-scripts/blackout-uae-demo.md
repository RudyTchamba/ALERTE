# Script démonstration vidéo — BLACKOUT UAE

## Objectif
Présendre le fonctionnement réel d’ALERTE lors de la crise financière fictive UAE, depuis le corpus jusqu’au résultat final enregistré.

## Données vérifiées
- Pays : Émirats arabes unis
- Scénario : `BLACKOUT-AE`
- Base documentaire : `Corpus national Émirats arabes unis — finance et cyber`
- Exercice : `EX-027` — BLACKOUT — UAE financial cyber crisis (AI)
- État : `completed`
- Modèle : `ai`

## Préparation
1. Lancer backend et frontend.
2. Se connecter avec le jeton facilitateur.
3. Passer l’interface en anglais.
4. Masquer tokens, clés, noms personnels et données de session.
5. Ouvrir Chrome en plein écran 1920×1080.

## Scénario commenté

### 1. Accueil — 0:00 à 0:20
**Action :** ouvrir `/`.

**Texte :** « This demonstration follows a completed fictional exercise in the UAE financial sector. ALERTE is not a cyberattack detection or neutralization system. »

**Mention obligatoire :** `FICTIONAL EXERCISE — NO REAL CYBERATTACK`.

### 2. Pays — 0:20 à 0:40
**Action :** ouvrir `/studio/countries?tab=countries`.

**Texte :** « We first select the country: the United Arab Emirates. The exercise also includes jurisdictions and institutions that must be distinguished. »

**Image :** montrer UAE uniquement.

### 3. Institutions — 0:40 à 1:10
**Action :** ouvrir `/studio/countries?tab=institutions`.

**Texte :** « The institutional map includes the central bank, the cyber authority, the telecommunications regulator, emergency management, financial free-zone regulators and a generic bank. »

**Image :** survoler CBUAE, CSC, TDRA, UAEDO, NCEMA, DFSA, FSRA, BANK et MOF sans décrire une action réelle.

### 4. Mandats — 1:10 à 1:35
**Action :** ouvrir `/studio/countries?tab=mandates`.

**Texte :** « Each mandate is proposed, sourced and subject to human validation. A missing source remains a gap rather than an assumed legal power. »

**Image :** montrer un mandat validé ou proposé; afficher le document, la citation et le statut.

### 5. Corpus UAE — 1:35 à 2:10
**Action :** ouvrir `/studio/knowledge/01M965VTPP1M5HV12FDVFW20E8`.

**Texte :** « The national corpus contains federal and financial free-zone documents. The interface also shows missing documents and their coverage. »

**Image :** montrer les 7 documents présents ou les informations réelles affichées par l’interface; ne pas extrapoler. Mentionner que la couverture peut contenir des lacunes.

### 6. Agents — 2:10 à 2:40
**Action :** ouvrir `/studio/agents`.

**Texte :** « Each institutional seat is represented by an agent. The agent searches evidence, formulates an answer and records a response. It acts inside the exercise environment only. »

**Image :** ouvrir CBUAE, CSC et DFSA ou FSRA; montrer institution, modèle et type de contrôleur sans secrets.

### 7. Scénario BLACKOUT — 2:40 à 3:25
**Action :** ouvrir `/studio/scenarios/01M965YA3G0DFJM7D4BC829PN8`.

**Texte :** « BLACKOUT has six fictional injects: settlement disruption, failed payments, a data breach, rumours, liquidity pressure and national coordination. »

**Image :** faire défiler les six injects. Montrer les destinataires institutionnels. Ne pas présenter les évènements comme réels.

### 8. Exercice complété — 3:25 à 3:55
**Action :** ouvrir `/studio/exercises/01M9663H8XFBAEGZT5Q6EGMN7V`.

**Texte :** « EX-027 is the completed AI exercise. The cockpit shows the seats, inject timeline and configuration. »

**Image :** montrer `completed`, les sièges CBUAE/CSC/TDRA/UAEDO/NCEMA/DFSA/FSRA/BANK/MOF, puis la configuration AI.

### 9. Salle d’exercice — 3:55 à 4:35
**Action :** ouvrir `/room/01M9663H8XFBAEGZT5Q6EGMN7V`.

**Texte :** « The exercise room shows how each inject moves through the institutional seats. We inspect the action, retrieved evidence and recorded outcome, but we do not convert them into legal judgments. »

**Image :** ouvrir plusieurs injects ou décisions visibles. Montrer par exemple une réponse avec source et une réponse `no_legal_basis_found` si elle apparaît réellement.

### 10. Lacunes — 4:35 à 5:05
**Action :** ouvrir `/gaps`.

**Texte :** « The gap view separates confirmed observations from hypotheses. It makes missing mandates, jurisdictional ambiguity and coordination dependencies visible. »

**Image :** filtrer l’exercice EX-027; montrer uniquement les résultats affichés.

### 11. Audit final — 5:05 à 5:25
**Action :** ouvrir `/audit/01M9663H8XFBAEGZT5Q6EGMN7V`.

**Texte :** « The final step is the ledger. We verify integrity, replay the sequence and review anchors or signatures if the interface exposes them. »

**Image :** cliquer sur `Verify` ou la fonction d’intégrité disponible. Lire uniquement le verdict réellement affiché.

### 12. Conclusion — 5:25 à 5:30
**Texte :** « ALERTE helps institutions prepare coordination under uncertainty. It records evidence and decisions but does not detect, contain or neutralize cyberattacks and does not produce legal conclusions. »

**Affichage final :** `FICTIONAL EXERCISE — NO REAL CYBERATTACK — NO LEGAL CONCLUSION`.

## Interdictions
- Ne pas dire que la banque centrale, les banques ou les régulateurs ont répondu à une vraie attaque.
- Ne pas présenter un mandat proposé comme validé en droit.
- Ne pas inventer un pourcentage, un score, un verdict ou une réduction du temps de réponse.
- Ne pas afficher un jeton ou une clé API.
