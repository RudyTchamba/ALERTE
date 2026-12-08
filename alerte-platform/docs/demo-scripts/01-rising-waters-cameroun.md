# Script de démonstration 1 — Rising Waters, Cameroun

## Objectif
Présenter le parcours complet ALERTE : création de l’espace, chargement des données, construction de la base de connaissances, validation des agents, création du scénario, préparation de l’exercice, exécution, lacunes, rapport et audit.

## Préparation technique
Démarrer le backend, puis le frontend.

```bash
cd backend
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Dans un second terminal :

```bash
cd frontend
npm run dev
```

Dans un troisième terminal, après connexion réseau :

```bash
ngrok http 5173
```

Utiliser l’URL `https://...ngrok-free.app/access` pour la démonstration publique.

## Durée conseillée
15 à 20 minutes.

## 1. Connexion
1. Ouvre `/access`.
2. Enregistre-toi comme un nouveau espace ou connecte-toi avec un jeton propriétaire.
3. Si tu crées un nouvel espace, choisis un nom tel que `ALERTE — Démonstration Cameroun`.
4. Conserve immédiatement le jeton propriétaire affiché une seule fois.
5. Clique sur **Continuer**.

Texte conseillé : « Nous commençons par un espace de travail isolé. Le jeton propriétaire représente l’administration de cet espace ; il n’est partagé qu’avec les personnes autorisées. »

## 2. Chargement des données du Cameroun
Dans le terminal backend :

```bash
cd backend
python -m app.cli knowledge build --country CM
python scripts/seed_rising_waters.py --until 8 --country CM --lang fr --ai-mode ai --allow-missing-kbs
```

Le premier chargement prépare la base nationale Cameroun à partir des documents publiés. Le script ajoute ensuite :

- le pays `Cameroun` et son code `CM` ;
- les institutions camerounaises, notamment MET, DPC, OPS, ART, MINSANTE et CTD ;
- le catalogue des actions ;
- les mandats proposés ;
- les agents ;
- le scénario `CM-01 — Rising Waters — Cameroun` ;
- l’exercice et ses sièges.

Important : le script affiche une fois le jeton propriétaire. Colle-le sur `/access` si tu veux reprendre la session depuis l’interface.

Texte conseillé : « Les données sont chargées par le même modèle d’API que l’interface. Les textes officiels servent de corpus, tandis que les événements de crue sont fictifs. »

## 3. Vérifier les pays et institutions
1. Dans le menu, ouvre **Pays & institutions**.
2. Sélectionne **Cameroun**.
3. Montre les institutions telles que Météo, Protection civile, opérateur mobile, régulateur et ministère de la Santé.
4. Ouvre l’onglet **Mandats**.
5. Présente les mandats comme proposés ou validés selon le résultat du chargement.

Texte conseillé : « Ici, le système distingue les institutions, les actions possibles et les mandats documentés. Une lacune n’est pas présumée seulement parce qu’un mandat manque : elle apparaît selon les règles du registre. »

## 4. Vérifier la base de connaissances
1. Ouvre **Bases de connaissances**.
2. Sélectionne la base `CM` correspondant au Cameroun.
3. Vérifie que les documents sont importés, les embeddings terminés et la version publiée.
4. Ouvre l’onglet **Recherche** et recherche par exemple `alerte de crue` ou `direction de la protection civile`.
5. Montre une citation ou un extrait trouvé.

Texte conseillé : « Chaque action de l’exercice peut être reliée à une source vérifiable. La recherche sert à empêcher l’agent de déduire une compétence sans preuve. »

## 5. Présenter les agents
1. Ouvre **Agents**.
2. Vérifie les agents liés à MET, DPC, OPS, ART et aux autres institutions.
3. Ouvre un agent, puis montre sa mission, ses instructions et ses droits d’accès.
4. Ouvre **Accès aux bases** ou **Droits de connaissance** et confirme que l’agent dispose de la base Cameroun.

Texte conseillé : « Chaque agent représente une institution. Il reçoit une mission et des sources limitées ; il ne représente pas la plateforme entière. »

## 6. Présenter le scénario
1. Ouvre **Scénarios**.
2. Sélectionne `CM-01 — Rising Waters — Cameroun`.
3. Parcours les injections du scénario dans l’ordre.
4. Présente les premiers événements : prévision, validation, alerte publique, panne de capteurs, réponse locale et fausses alertes.
5. Vérifie le statut **Prêt** si les contrôles du scénario sont satisfaits.

Texte conseillé : « Le scénario fournit les événements et les demandes attendues. Il ne dicte pas les décisions des agents. »

## 7. Configurer et lancer l’exercice
1. Ouvre **Exercices**.
2. Sélectionne l’exercice `Rising Waters CM — autopilot REAL MODEL`.
3. Ouvre sa page de cockpit.
4. Vérifie les sièges : une institution et un agent par siège.
5. Corrige les erreurs ou avertissements proposés par les vérifications.
6. Clique sur **Enregistrer les sièges** si une modification a été faite.
7. Clique sur **Marquer prêt**, puis sur **Lancer**.



Texte conseillé : « Avant le lancement, ALERTE vérifie les bases, les mandats, les agents, les sièges et les injections. Tout blocage doit être corrigé ; un avertissement doit être expliqué. »

## 8. Suivre l’exercice en temps réel
1. Clique sur **Ouvrir la salle**.
2. Présente les injects au fur et à mesure qu’ils arrivent.
3. Observe les messages échangés entre les institutions.
4. Montre les décisions prises par chaque agent et les citations utilisées.
5. Termine avec les six à quinze événements selon l’état de l’exercice.

Texte conseillé : « Chaque étape doit montrer ce que l’agent sait, ce qu’il décide, sur quelle source il s’appuie et à quelle institution il s’adresse. »

## 9. Fin de l’exercice
À la fin :

1. Ouvre **Lacunes**.
2. Examine les lacunes détectées, leurs sources et leurs preuves.
3. Sépare les lacunes confirmées des hypothèses.
4. Ouvre **Rapports**.
5. Sélectionne l’exercice terminé.
6. Clique sur **Générer le rapport**.
7. Consulte le rapport, les versions et les exports disponibles.
8. Ouvre **Audit** pour retrouver la chronologie et vérifier la traçabilité.
9. Termine avec **Évaluation** pour montrer les indicateurs disponibles.

Texte conseillé : « Une lacune n’est pas une accusation automatique : elle doit être traçable, sourcée et distinguée des hypothèses. »

## Fin conseillée
« Pour le Cameroun, nous avons parcouru la chaîne complète : données réelles et sources, institutions, mandats, agents, scénario fictif, exécution collaborative, détection des lacunes, rapport et audit. »
