# Script de démonstration 2 — BLACKOUT, Émirats arabes unis

## Objectif
Présenter une crise cyber financière fictive au sein d’un cadre institutionnel réel des Émirats arabes unis : données juridiques, crise nationale, autorités fédérales, zones financières DIFC/ADGM, exécution, lacunes et rapport.

## Préparation technique
Démarrer le backend et le frontend.

```bash
cd backend
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Dans un second terminal :

```bash
cd frontend
npm run dev
```

Dans un troisième terminal :

```bash
ngrok http 5173
```

Ouvre `https://...ngrok-free.app/access`.

## Durée conseillée
15 à 20 minutes.

## 1. Connexion
1. Ouvre `/access`.
2. Connecte-toi avec le jeton propriétaire d’un espace existant ou crée un nouvel espace.
3. Conserve le jeton dans un endroit sûr.
4. Clique sur **Continuer**.

Texte conseillé : « Pour BLACKOUT, nous utilisons une crise entièrement fictive, mais des institutions et des textes réels des Émirats arabes unis. »

## 2. Chargement du corpus et des données
Dans le terminal backend :

```bash
cd backend
python scripts/seed_blackout_uae.py --token <JETON_PROPRIETAIRE> --api http://localhost:8000 --corpus-dir data/corpus_src/AE --with-mandates
```

Le script :

- crée ou retrouve le pays Émirats arabes unis ;
- crée la base `Corpus national Émirats arabes unis — finance et cyber` ;
- importe les documents disponibles du corpus ;
- construit les vecteurs si le service d’embedding est disponible ;
- crée les institutions ;
- crée les actions du catalogue ;
- propose les mandats issus du corpus ;
- crée neuf agents ;
- importe six événements du scénario `BLACKOUT-AE` ;
- crée l’exercice avec neuf sièges.

Texte conseillé : « Les documents attendus absent du corpus restent marqués comme à obtenir. Ils ne sont pas remplacés par une source inventée. »

## 3. Vérifier le pays et les institutions
1. Ouvre **Pays & institutions**.
2. Sélectionne **Émirats arabes unis**.
3. Montre les institutions fédérales : CBUAE, CSC, TDRA, UAEDO, NCEMA et MOF.
4. Montre ensuite DFSA pour DIFC, FSRA pour ADGM et la banque générique.
5. Ouvre le registre des mandats.

Texte conseillé : « La démonstration montre une difficulté réelle : une crise financière peut concerner des autorités fédérales, des zones financières autonomes et un opérateur bancaire privé fictif. »

## 4. Examiner les mandats proposés
1. Dans **Pays & institutions**, ouvre **Mandats**.
2. Filtre ou sélectionne les mandats proposés.
3. Ouvre les sources d’un mandat.
4. Vérifie l’article, le document et l’extrait exact.
5. Explique que les mandats ne sont pas présumés définitivement validés.

Texte conseillé : « Ici, l’humain reprend la décision. ALERTE propose et cite ; il ne transforme pas automatiquement une proposition en compétence officielle validée. »

## 5. Vérifier la base de connaissances
1. Ouvre **Bases de connaissances**.
2. Sélectionne `Corpus national Émirats arabes unis — finance et cyber`.
3. Vérifie la liste des textes disponibles.
4. Recherche par exemple `incident reporting`, `personal data breach` ou `financial stability`.
5. Compare les résultats aux documents présents et aux documents attendus mais absent.

Texte conseillé : « Les événements sont fictifs. Les textes officiels permettent de distinguer ce que chaque institution peut ou doit faire. »

## 6. Présenter les agents
1. Ouvre **Agents**.
2. Présente les neuf agents : CBUAE, CSC, TDRA, UAEDO, NCEMA, DFSA, FSRA, BANK et MOF.
3. Ouvre l’agent CBUAE.
4. Montre sa mission, ses instructions anglaises et ses droits d’accès au corpus.
5. Ouvre les agents DFSA et FSRA pour montrer la distinction entre les zones financières.

Texte conseillé : « Chaque agent doit rester dans son mandat. Il peut informer une autre institution, mais il ne doit pas lui attribuer une compétence qui n’est pas étayée. »

## 7. Présenter le scénario BLACKOUT
1. Ouvre **Scénarios**.
2. Sélectionne `BLACKOUT-AE — BLACKOUT — When the UAE Financial System Goes Dark`.
3. Parcours les six injects :
   - D1 07:40 : extinction des systèmes de règlement ;
   - D1 09:30 : cartes et distributeurs en panne ;
   - D1 12:00 : fuite de données client ;
   - D1 15:00 : rumeurs virales d’effondrement bancaire ;
   - D1 18:00 : crise de liquidité ;
   - D2 08:00 : coordination nationale.
4. Vérifie les destinataires et les actions attendues de chaque inject.

Texte conseillé : « Chaque inject est une information fictive. Ce sont les agents qui doivent identifier qui intervient, quelles actions sont attendues et quelles autorités doivent être informées. »

## 8. Préparer et lancer l’exercice
1. Ouvre **Exercices**.
2. Sélectionne `BLACKOUT — UAE financial cyber crisis (AI)` si il a été créé.
3. Ouvre le cockpit.
4. Vérifie les neuf sièges et leurs agents.
5. Contrôle les résultats de préparation : blocages, avertissements et bases accessibles.
6. Corrige les mandats ou sources si nécessaire.
7. Clique sur **Enregistrer les sièges** si tu modifies quoi que ce soit.
8. Clique sur **Marquer prêt**, puis sur **Lancer**.

Si tu fais une démonstration sans modèle réel, utilise plutôt le seed de démonstration Cameroun ou configure un mode scripté disponible dans la création d’exercice.

Texte conseillé : « Le cockpit empêche le lancement si une vérification bloquante existe. Ici, la présence du texte officiel est plus importante que le nombre d’agents. »

## 9. Suivre les six moments de crise
1. Clique sur **Ouvrir la salle**.
2. Présente l’inject D1 07:40 : CBUAE et CSC doivent contenir l’incident et coordonner le suivi.
3. Passe à D1 09:30 : montre l’impact sur les paiements et les zones financières.
4. Présente D1 12:00 : oppose l’obligation de protection des données à la coordination cyber.
5. Présente D1 15:00 : montre la gestion des rumeurs et la communication publique.
6. Présente D1 18:00 : montre la demande de liquidité d’urgence.
7. Termine avec D2 08:00 : montre qui coordonne la réponse nationale et les télécoms.

Texte conseillé : « Sur chaque inject, demandez trois choses : quelle institution peut agir, quelle preuve existe, quelle autre autorité doit être informée. »

## 10. Fin de l’exercice
1. Ouvre **Lacunes**.
2. Examine les lacunes liées aux compétences, mandats, coordination et sources.
3. Vérifie qu’une lacune ne dépend pas d’un mandat uniquement proposé.
4. Ouvre **Rapports**.
5. Sélectionne l’exercice terminé et génère le rapport.
6. Vérifie les citations, versions et exports.
7. Ouvre **Audit** pour montrer la chronologie complète.
8. Termine sur **Évaluation** pour présenter les indicateurs disponibles.

Texte conseillé : « La conclusion ne doit pas être “qui a tort”. Elle doit dire quelles compétences étaient documentées, quelles autorités étaient concernées, quelles actions ont manqué et quelles preuves ont été utilisées. »

## Fin conseillée
« Pour BLACKOUT, nous avons démontré que les agents peuvent coordonner une crise cyber financière seulement dans les limites documentées de leurs institutions. Les événements sont fictifs, les sources sont vérifiables et chaque décision peut être auditée. »
