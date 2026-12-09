# Agent BYRVOX dans le portail éditeur

## Titres accrocheurs et classement précis — 8 décembre 2026

Appliquer les [critères éditoriaux du propriétaire](CRITERES_EDITORIAUX_MEDIAS.md) avant chaque sélection, rédaction, traduction et correction autorisée. Le titre met en avant le sujet, l’action et le fait le plus fort vérifié ; un ton factuel ne signifie pas une accroche fade. Préserver les devises, plafonds, attributions et contestations qui changent le sens. Ne pas masquer une annonce forte derrière une question pratique secondaire.

Définir le sujet principal et l’angle avant le titre, la rubrique, les tags et la photo. Choisir la rubrique existante la plus précise et justifier chaque tag par le contenu réel. Pour BUZZEUR, les tags alimentent aussi les rubriques publiques : Pop culture est réservé à la culture populaire contemporaine et au divertissement, jamais un repli pour patrimoine, histoire, musée, sciences ou environnement. Ne pas déplacer artificiellement ces sujets vers Buzz ou Insolite.

Les critères consolidés comprennent les photos fidèles au sujet principal, leurs droits et cadrages, la vérification et l’originalité des textes, les traductions intégrales et la cohérence des aperçus sociaux. Ils complètent les protocoles propres aux médias et ne modifient pas les règles de révision, de publication ni de publicité ci-dessous.

## Révision humaine — règle prioritaire du 7 décembre 2026

La veille, la recherche, la rédaction et les traductions restent automatiques. Tout nouveau contenu généré par IA est enregistré en **review**, en attente d’une véritable révision humaine de la version et de chaque langue à publier, titres, résumés, textes alternatifs et légendes compris. Les contrôles d’un agent, `verified:true`, un commit GitHub, une préparation MCP et les anciens champs `approved_by` ne constituent jamais cette révision. Ne jamais inventer une identité, une signature ou un événement d’approbation humaine.

Avant toute livraison, le contexte serveur doit exposer `publicationPolicy.humanReviewRequired:true`, `agentCanApprove:false` et `deliveryCreates:"review"`. Si ce marqueur manque, conserver la proposition privée et signaler le déploiement incomplet ; ne pas appeler un ancien publieur. Le reçu **awaiting_review** confirme uniquement un brouillon persistant. Un reçu **recorded** doit être interprété avec `originalStatus` ; **duplicate** ne prouve pas une publication. Un passage avec zéro publication est normal et doit être signalé sans forcer de quota.

La publication se fait par la rédaction authentifiée dans Rockhaven One après la révision réelle. Les créneaux de l’agent règlent la préparation ; aucun ordonnanceur de publication différée validée par un humain n’a été identifié dans cette version. Ne pas prétendre qu’un `plannedFor`, un manifeste ou une préparation programme une publication. Si un tel circuit est ajouté, il devra vérifier la preuve humaine de la version et de la langue effectivement publiées. L’admissibilité **AdSense est distincte** et ne doit jamais empêcher la publication d’un contenu validé éditorialement.

L’apport du média doit être identifiable au-delà de la source : comparaison documentée, chronologie vérifiée, explication ou conséquences utiles. Éviter les simples reformulations de tweets, dépêches et communiqués ; séparer faits, interprétations et éléments non confirmés. Privilégier les sources primaires et vérifier l’indépendance des confirmations. Comparer les doublons dans chaque média et entre BYRVOX et BUZZEUR, sans modifier ADN. Ne pas ajouter du remplissage pour atteindre une longueur.

L’espace **BYRVOX → Agent BYRVOX** affiche les signaux de préparation, les sujets annoncés, les reçus de publication, le calendrier éditorial et les consignes effectivement enregistrées. Propriétaire et approbateurs peuvent consulter ; seul le propriétaire modifie les réglages. Le portail reste sur son domaine éditeur et conserve les sessions et rôles existants.

## Correspondance obligatoire entre photographie et sujet — 8 décembre 2026

Pour chaque article, définir son sujet principal avant la recherche d’image. La photographie doit montrer directement la personne, l’entité ou l’événement qui constitue ce sujet principal. Un article centré sur une personne doit montrer cette personne, dont l’identité est confirmée par une source fiable et nommée. Ainsi, un article consacré à Kai Cenat doit montrer Kai Cenat : une image ou un logo de Twitch ne le remplace jamais.

Ne jamais substituer au sujet principal un logo de plateforme, de partenaire ou de sponsor, un stade, un bâtiment, une ville, un drapeau ou un autre visuel générique au seul motif d’un lien secondaire. Un tel élément convient uniquement lorsqu’il est lui-même le sujet principal explicite de l’article. Une légende honnête ne rend pas pertinente une image hors sujet.

Choisir une vraie photographie nette ; vérifier la source, l’identité, le contexte, les droits de réutilisation et la date de prise de vue disponible. Inspecter réellement l’image et ses cadrages ; les visages doivent rester visibles, nets et entiers dans les rendus utilisés. Identifier toute archive et son contexte réel dans les légendes de toutes les langues actives, sans lui attribuer l’événement rapporté. Préserver les crédits et les contrôles d’unicité existants.

Si aucune photographie adéquate, autorisée et vérifiée n’est disponible, conserver le candidat en brouillon, signaler précisément le manque et poursuivre la recherche ou réduire l’édition. Ne jamais compléter l’article avec une illustration hors sujet. Cette consigne remplace toute tolérance antérieure de visuel de repli ; les horaires, pauses, contrôles techniques et règles de révision humaine existants restent applicables.

## Ce que les statuts signifient

- Un import en révision est confirmé uniquement par le reçu D1 écrit avec le brouillon et sa révision. Un compte rendu « completed » ne prouve pas une publication.
- Les signaux de recherche, rédaction, vérification, traduction et livraison sont déclarés par l’agent authentifié et portent leur heure de réception. Une étape active sans nouveau signal pendant vingt minutes n’est plus présentée comme une activité en cours confirmée.
- Les sujets annoncés portent une étape, un angle, un ton et un créneau indicatif. Un titre proposé n’est pas une promesse de publication. Les sujets écartés et déjà enregistrés au CMS disparaissent de cette file.
- Les brouillons CMS et les révisions d’articles déjà en ligne sont identifiés séparément. PULSE AI et Studio AI restent des outils manuels distincts.
- La tâche externe se réveille chaque heure à :00, fuseau America/Toronto. Les jours et la fréquence éditoriale enregistrés au portail déterminent les passages autorisés. Le serveur applique pause, créneaux et plafond aux nouvelles livraisons horaires. Les commandes thématiques et corrections de photo alimentent également la révision humaine ; elles ne publient plus directement une nouvelle version.

## Liaison privée, sans secret persistant

Les réglages et les titres non publiés restent en D1 protégé. La lecture anonyme de `/api/newsroom/agent` et `/api/agent/byrvox` est refusée. Aucun secret n’est ajouté au dépôt ou à la tâche.

Le processus de l’agent crée un secret aléatoire de 256 bits qu’il conserve uniquement en mémoire. Le droit existant d’écriture sur la branche `main` du dépôt approuvé autorise la session : l’agent y écrit seulement l’empreinte SHA-256 et une expiration de deux heures dans `newswire/agent-access/<heure-UTC>/<empreinte>.json`. Une empreinte n’est pas un jeton utilisable. Chaque session possède son document ; un redémarrage ou un contrôle manuel ne remplace donc pas une session encore active. L’API vérifie ce document depuis le chemin fixe du dépôt, la date et le secret reçu par HTTPS. L’accès est limité aux réglages éditoriaux et aux comptes rendus ; la session autorise la préparation de brouillons privés, jamais leur validation humaine ou leur publication.

### Liaison par le navigateur

La page opérationnelle `https://byrvox.today/agent-session` offre les mêmes opérations par des commandes visibles. C’est le parcours recommandé dans un environnement qui ne dispose pas d’un accès HTTP direct au site. Elle ne donne aucun accès aux données privées avant l’approbation de la session dans GitHub, et ne modifie pas la connexion des éditeurs.

1. Ouvrir cette page, renseigner l’heure UTC planifiée de l’édition, puis choisir « Créer la session ». Garder l’onglet ouvert pendant le passage : le secret n’existe qu’en mémoire dans cet onglet.
2. Lire le chemin et le document de preuve affichés ; déposer ce document exact sur `main` dans le dépôt approuvé avec le connecteur GitHub. Aucun secret n’est affiché ou à recopier.
3. Choisir « Lire les consignes ». Après autorisation, lire les réglages, leur version et l’indication `due`. Respecter une pause ou un créneau non autorisé.
4. Utiliser le formulaire de compte rendu pour envoyer l’étape réelle, son explication et les sujets annoncés au format JSON. Le formulaire reprend la dernière version des consignes lues. Utiliser `origin: automation` pour un passage réel et `manual-check` avec une liste vide pour une vérification de liaison. Vérifier le reçu affiché après l’envoi.
5. Relire les consignes avant publication et en cas de conflit 409. Terminer le passage avec un compte rendu `completed`, `blocked` ou `skipped`, puis fermer la session et l’onglet. Ne pas réutiliser la preuve expirée.

Respecter les contrôles du navigateur. Si la page refuse l’accès ou si la liaison ne peut être autorisée, signaler l’obstacle et ne pas publier sous des consignes inconnues. Ne pas modifier l’authentification, les permissions réseau ou les protections du site pour continuer.

### Séquence avec le client HTTP, lorsque ce parcours est disponible

1. Lire le script actuel `scripts/byrvox-agent-session.py` depuis `main` du dépôt GitHub autorisé. Lancer `python scripts/byrvox-agent-session.py --hour YYYY-MM-DDTHH` dans une session d’exécution conservée. Il affiche uniquement un objet `access-proof` contenant `path` et `document`. Ne pas lancer un processus détaché.
2. Créer ce document JSON exact sur `main` au chemin affiché avec le connecteur GitHub autorisé. Si le fichier existe, le lire puis le remplacer avec son SHA ; ne pas écraser les autres fichiers. La preuve expire en deux heures et le secret reste dans le processus Python. Ne jamais imprimer, exporter ou sauvegarder un secret.
3. Envoyer `{"action":"config"}` suivi d’une vraie fin de ligne au stdin du processus. L’API renvoie `settings`, sa `version`, `due` et les prochains créneaux. Si les réglages sont inaccessibles, ne pas publier. Si `enabled=false` ou `due=false`, déclarer `skipped` avec une explication puis fermer la session. Un créneau futur de moins d’une heure peut être préparé, mais sa livraison attend l’heure de l’édition.
4. Appliquer `maxArticles` (toujours au plus sept), `tone`, `articleLength`, `regionPriority`, `topics` et `editorialNotes` à la préparation. Ces préférences n’autorisent jamais l’invention de faits, de photos ou de citations et ne suppriment pas les exigences de vérification, droits, dédoublonnage et sept traductions. Les objectifs géographiques historiques restent la référence lorsqu’une préférence ne les modifie pas.
5. Envoyer un compte rendu au démarrage puis à chaque étape réelle avec `{"action":"report","data":{"stage":"researching","detail":"Description factuelle du travail","settingsVersion":0,"origin":"automation","plans":[]}}`. Le client ajoute l’heure de l’édition. Étapes : `researching`, `writing`, `verifying`, `translating`, `ready`, `publishing`, `completed`, `blocked`, `skipped`.
6. Dès la sélection de sujets, renseigner `plans` et conserver les sujets non écartés dans les comptes rendus suivants. Chaque plan contient `{id,title,category,stage,tone,angle,sourceCount,plannedFor}`. `id` est l’eventKey futur, `stage` vaut `proposed`, `researching`, `writing`, `verifying`, `translating`, `ready` ou `discarded`. `tone` vaut `factuel`, `pedagogique`, `analytique` ou `synthese`. `plannedFor` est une date ISO avec fuseau ou null. Ne pas envoyer de texte intégral, de secret, de données personnelles ou de notes de raisonnement interne.
7. Relire `config` avant de livrer. Respecter une pause ou un changement de réglage intervenu pendant la préparation. Un compte rendu basé sur une ancienne `settingsVersion` est refusé avec 409 : relire les réglages, adapter le travail puis réémettre le compte rendu. Préparer chaque brouillon par la route privée décrite ci-dessous et dans `docs/EDITION_HORAIRE.md`. Un reçu awaiting_review n’est pas une publication.
8. Envoyer `completed` avec le nombre réellement publié et les obstacles après relecture des reçus, ou `blocked` en cas d’échec. Même un passage avec zéro article doit être signalé. Terminer par `{"action":"close"}`. Un contrôle de liaison réalisé hors passage emploie `origin:"manual-check"` avec `plans:[]` ; il ne doit jamais être présenté comme une exécution automatique.

Si la connexion à la source GitHub ou à l’API échoue, rendre compte de l’obstacle. Une erreur réseau ne démontre pas une panne publique. N’envoyer le secret qu’aux origines BYRVOX prévues par le script ; ne pas contourner un refus HTTP 401/403. Une session perdue se remplace par une nouvelle preuve approuvée, sans réutiliser un secret écrit sur disque.

## Préparer un brouillon BYRVOX sans publier son texte sur GitHub

Après `config`, vérifier le marqueur de révision humaine et la version des consignes. Envoyer au client conservé une commande par rang :

```json
{"action":"prepare","data":{"settingsVersion":0,"rank":1,"story":{"eventKey":"identifiant-stable","title":"…","category":"…","summary":"…","body":"…","verified":true,"sources":[],"photo":{},"translations":{}}}}
```

Cet exemple explique l’enveloppe ; `story` doit satisfaire le contrat complet de `lib/newswire/edition.ts` et [EDITION_HORAIRE.md](EDITION_HORAIRE.md). La photographie doit être une URL HTTPS directe d’un hôte autorisé ; aucun chemin `media/` GitHub pour ce circuit privé. La commande appelle `POST /api/agent/byrvox/drafts` avec `{settingsVersion,rank,story}`, la session existante et son heure. Le serveur conserve texte, photo, traductions et révision dans le CMS privé. Il n’accepte aucun champ de validation humaine ou d’autorisation publicitaire fourni par l’agent.

Reprendre le même rang après interruption. Le reçu `private-wire:<heure>:<rang>` reste idempotent et ne remplace aucun contenu ou retrait manuel. Seule l’empreinte d’accès temporaire va sur GitHub ; **ne pas déposer un brouillon non relu dans le dépôt public**. Si le transport privé est indisponible, conserver le brouillon privé et signaler le blocage.

## API du portail

- `GET /api/newsroom/agent` : aperçu privé, file et journal ; propriétaire ou approbateur.
- `PUT /api/newsroom/agent` : `{version,value}` ; propriétaire, même origine et contrôle de version. Un conflit renvoie 409 et conserve les modifications existantes.
- `GET /api/agent/byrvox` : réglages pour la session de l’agent, autorisée par `Authorization: Bearer …` et `X-BYRVOX-Edition`.
- `POST /api/agent/byrvox` : compte rendu privé pour la même édition. Le schéma, la taille et l’horizon sont vérifiés.
- `POST /api/agent/byrvox/drafts` : préparation privée `{settingsVersion,rank,story}`, même authentification ; 600 000 octets maximum ; toujours review, jamais publié.

Les sauvegardes du portail ne réécrivent pas le calendrier de la plateforme : elles s’appliquent au prochain passage horaire et au contrôle serveur de livraison. Le calendrier distingue créneaux prévus, comptes rendus reçus et articles effectivement publiés.
