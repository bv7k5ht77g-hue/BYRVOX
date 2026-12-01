# Agent BUZZEUR dans le portail éditeur

Le suivi se trouve dans **BUZZEUR → Agent BUZZEUR** : https://byrvox.noventra.ca/admin?site=buzzeur&section=agent. Il propose les mêmes vues que BYRVOX : suivi, articles à venir, calendrier et ligne éditoriale. Propriétaire et approbateurs consultent ; seul le propriétaire enregistre les consignes. Les données, preuves d’accès et publications des deux médias restent séparées.

## Réglages et calendrier

L’agent externe se réveille chaque heure, fuseau America/Toronto. Les jours, la fréquence et l’heure de référence du portail déterminent les créneaux éditoriaux autorisés. La pause, le calendrier et le maximum de 1 à 15 articles sont contrôlés avant une nouvelle livraison. Les reprises déjà enregistrées restent idempotentes.

La configuration BUZZEUR existante est conservée : activation et région ne sont pas réinitialisées. Les anciens et nouveaux réglages utilisent la même version ; une sauvegarde concurrente renvoie 409. L’ancien accès public ne fournit que l’activation, la cible historique et la région courte. Le ton, la longueur, les thèmes, les notes, le calendrier et les sujets en préparation passent par la liaison privée.

Les quatre tons sont factuel, pédagogique, analytique et synthétique ; les trois longueurs sont court, standard et approfondi. Les préférences éditoriales ne suppriment jamais la vérification des faits, les droits des images, les huit traductions, le dédoublonnage ou les exclusions publicitaires manuelles. Les contrôles NASA/PULSE et Studio AI restent des opérations manuelles distinctes.

## Exécution horaire hébergée

La tâche Sites « Publier BUZZEUR chaque heure » est l’unique horloge. Elle se réveille en `America/Toronto`, convertit son `scheduled_for` en heure UTC `YYYY-MM-DDTHH` et transmet ce créneau par un commit `BUZZEUR clock YYYY-MM-DDTHH` sur `main`. Ce commit reprend l’arbre de son parent, sans modifier de fichier. Une reprise conserve le créneau et les rangs d’origine.

Le workflow GitHub Actions **BUZZEUR · Édition horaire** prend en charge le passage sur un exécutant hébergé. Le client officiel `scripts/byrvox-agent-session.py` assure la liaison HTTP. Le navigateur manuel reste disponible sur https://byrvox.today/agent-session?site=buzzeur. Le reçu du contrôle manuel du 28 novembre 2026 à 10 h 15, heure de Toronto, concerne cette session navigateur.

Le diagnostic de chaque échec doit préciser le canal effectivement utilisé, l’outil, l’heure du contrôle et l’erreur observée, sans secret ni données personnelles. Distinguer capacité absente, erreur de réseau, refus HTTP, session non autorisée et erreur de données. Ne pas recopier une panne d’un passage précédent comme si elle venait d’être vérifiée.

## Avant chaque passage

1. Lire ce document et docs/EDITION_HORAIRE_BUZZEUR.md depuis main du dépôt GitHub approuvé bv7k5ht77g-hue/BYRVOX.
2. Sur l’exécutant, démarrer le client avec `--media buzzeur --hour YYYY-MM-DDTHH` pour l’heure planifiée. Garder le processus ouvert jusqu’à la réponse à `close`.
3. Écrire sur `main` le document d’empreinte exact produit par le client à son chemin `buzzeur-newswire/agent-access/<heure>/<empreinte>.json`. La preuve publique est valable deux heures. Le secret reste dans la mémoire du client.
4. Dans la même session, demander `config` et lire `settings.value`, `settings.version` et `due`. En mode édition, si `settings.value.enabled=false` ou `due=false`, transmettre `skipped` avec `plans=[]`, vérifier le reçu et fermer. Si la liaison échoue, consigner le blocage et terminer. Garder les consignes privées hors des journaux publics.
5. Appliquer maxArticles, tone, articleLength, regionPriority, topics, editorialNotes et schedule. Les priorités historiques détaillées du protocole restent applicables sauf préférence explicite enregistrée. La sélection peut être plus courte que le plafond lorsque les faits, les photos ou les traductions sont insuffisants.

La preuve d’accès est propre au média et à la session. Des sessions distinctes peuvent coexister. À toute réponse 401/403, respecter le refus et terminer le passage.

**Diagnostic de liaison.** Dans le contexte de l’exécutant horaire, après lecture de la version, envoyer `report` avec `origin=manual-check`, `plans=[]` et la version effectivement lue. Vérifier dans la réponse du portail l’identifiant `<heure>:manual-check`, l’heure, l’origine, la version et la fraîcheur de `updatedAt`, puis fermer la même session. Au cours de ce contrôle, seule la preuve d’accès est écrite dans le dépôt. Le décompte est de zéro article, zéro manifeste et zéro appel de livraison. Le reçu valide la liaison de cet exécutant. La publication effective se mesure dans une édition ultérieure.

## Transmettre les étapes réelles

Après lecture des consignes en mode édition, utiliser `report` avec `origin=automation` et la version lue. Au démarrage puis à chaque étape réellement atteinte, décrire brièvement le travail accompli.

researching, writing, verifying, translating, ready, publishing, completed, blocked ou skipped.

Dès la sélection de sujets, renseigner le champ privé `plans` (**Sujets annoncés JSON**) avec une liste (au plus 30) d’objets :
`{id,title,category,stage,tone,angle,sourceCount,plannedFor}`.

- id : futur eventKey, 3 à 130 caractères, minuscules ASCII et tirets.
- category : une rubrique BUZZEUR autorisée par le protocole.
- stage : proposed, researching, writing, verifying, translating, ready ou discarded.
- tone : factuel, pedagogique, analytique ou synthese.
- plannedFor : horodatage ISO avec fuseau, ou null si aucun créneau n’est confirmé.
- angle : description éditoriale courte ; sourceCount : nombre de sources réellement consultées.

Conserver les sujets actifs dans les comptes rendus suivants. Ne jamais envoyer un texte intégral, des secrets, des données personnelles ou des notes de raisonnement interne. Un titre proposé n’est pas une promesse de publication. Les sujets déjà présents dans le CMS et ceux écartés quittent la file annoncée.

Chaque compte rendu reprend la version des consignes lues. En cas de 409, relire les consignes, adapter le travail et réémettre le compte rendu. Relire aussi les consignes avant la livraison.

## Livraison et vérification

Le client de livraison `scripts/publish-buzzeur.py` utilise `/api/buzzeur/newswire` après l’approbation sur `main` des articles et de leurs images, la relecture de la version du portail et l’arrivée de l’heure planifiée. La page https://byrvox.today/buzzeur-newswire?hour=YYYY-MM-DDTHH&count=N offre aussi la livraison manuelle du même manifeste. N correspond au nombre réel d’articles, dans le plafond du portail.

Relire le registre et le flux public par HTTP. Compter une nouvelle publication après le reçu `published` du rang et la relecture réussie des huit versions, de la photographie et du lien public de l’article. Compter séparément `recorded`, `duplicate`, `paused` et les rangs absents. Si une vérification échoue, consigner le rang et garder la même heure pour la reprise.

Transmettre `completed`, `blocked` ou `skipped` selon le résultat, vérifier le reçu puis fermer la session. Même une édition sans article est signalée. Conserver le bilan public `report.json` selon le protocole, sans titres privés encore en préparation.

Un signal actif sans mise à jour pendant vingt minutes devient non confirmé ; les livraisons sont comptées uniquement à partir des reçus réellement enregistrés.

## API privées

- GET/PUT /api/newsroom/buzzeur/agent : consultation propriétaire/approbateur et modification propriétaire, sur le domaine éditeur ; PUT reçoit `{version,value}`.
- GET/POST /api/agent/buzzeur : lecture des consignes et comptes rendus de la session BUZZEUR ; autorisation temporaire par empreinte GitHub, Authorization Bearer et X-BUZZEUR-Edition.
- Une modification du calendrier au portail ne réécrit pas le réveil externe horaire : elle règle les passages éditoriaux autorisés.
