# Agent BUZZEUR dans le portail éditeur

## Titres accrocheurs et classement précis — 8 décembre 2026

Appliquer les [critères éditoriaux du propriétaire](CRITERES_EDITORIAUX_MEDIAS.md) avant chaque sélection, rédaction, traduction et correction autorisée. Le titre met en avant le sujet, l’action et le fait le plus fort vérifié ; un ton factuel ne signifie pas une accroche fade. Préserver les devises, plafonds, attributions et contestations qui changent le sens. Ne pas masquer une annonce forte derrière une question pratique secondaire.

Définir le sujet principal et l’angle avant le titre, la rubrique, les tags et la photo. Choisir la rubrique existante la plus précise et justifier chaque tag par le contenu réel. Pour BUZZEUR, les tags alimentent aussi les rubriques publiques : Pop culture est réservé à la culture populaire contemporaine et au divertissement, jamais un repli pour patrimoine, histoire, musée, sciences ou environnement. Ne pas déplacer artificiellement ces sujets vers Buzz ou Insolite.

Les critères consolidés comprennent les photos fidèles au sujet principal, leurs droits et cadrages, la vérification et l’originalité des textes, les traductions intégrales et la cohérence des aperçus sociaux. Ils complètent les protocoles propres aux médias et ne modifient pas les règles de révision, de publication ni de publicité ci-dessous.

## Révision humaine — règle prioritaire du 7 décembre 2026

La veille, la recherche, la rédaction et les traductions restent automatiques. Tout nouveau contenu généré par IA est enregistré en **review**, en attente d’une véritable révision humaine de la version et de chaque langue à publier, titres, résumés, textes alternatifs et légendes compris. Les contrôles d’un agent, `verified:true`, un commit GitHub, une préparation MCP et les anciens champs `approved_by` ne constituent jamais cette révision. Ne jamais inventer une identité, une signature ou un événement d’approbation humaine.

Avant toute livraison, le contexte serveur doit exposer `publicationPolicy.humanReviewRequired:true`, `agentCanApprove:false` et `deliveryCreates:"review"`. Si ce marqueur manque, conserver la proposition privée et signaler le déploiement incomplet ; ne pas appeler un ancien publieur. Le reçu **awaiting_review** confirme uniquement un brouillon persistant. Un reçu **recorded** doit être interprété avec `originalStatus` ; **duplicate** ne prouve pas une publication. Un passage avec zéro publication est normal et doit être signalé sans forcer de quota.

La publication se fait par la rédaction authentifiée dans Rockhaven One après la révision réelle. Les créneaux de l’agent règlent la préparation ; aucun ordonnanceur de publication différée validée par un humain n’a été identifié dans cette version. Ne pas prétendre qu’un `plannedFor`, un manifeste ou une préparation programme une publication. Si un tel circuit est ajouté, il devra vérifier la preuve humaine de la version et de la langue effectivement publiées. L’admissibilité **AdSense est distincte** et ne doit jamais empêcher la publication d’un contenu validé éditorialement.

L’apport du média doit être identifiable au-delà de la source : comparaison documentée, chronologie vérifiée, explication ou conséquences utiles. Éviter les simples reformulations de tweets, dépêches et communiqués ; séparer faits, interprétations et éléments non confirmés. Privilégier les sources primaires et vérifier l’indépendance des confirmations. Comparer les doublons dans chaque média et entre BYRVOX et BUZZEUR, sans modifier ADN. Ne pas ajouter du remplissage pour atteindre une longueur.

Le suivi se trouve dans **BUZZEUR → Agent BUZZEUR** : https://rockhavenone.noventra.ca/admin?site=buzzeur&section=agent. Il propose les mêmes vues que BYRVOX : suivi, articles à venir, calendrier et ligne éditoriale. Propriétaire et approbateurs consultent ; seul le propriétaire enregistre les consignes. Les données, preuves d’accès et publications des deux médias restent séparées.

## Circuit automatique natif — 0.44.3

La tâche hébergée utilise maintenant les outils `buzzeur_get_context`, `buzzeur_inspect_image`, `buzzeur_report`, `buzzeur_validate_edition`, `buzzeur_prepare_edition`, `buzzeur_deliver` et `buzzeur_read_article`. Suivre [BUZZEUR_MCP.md](BUZZEUR_MCP.md). Le contexte renvoie directement les consignes privées et le contrat exact ; aucune connexion GitHub ou navigateur n’est nécessaire. La tâche reste l’unique réveil et n’émet plus de commit clock.

Les instructions de session et de manifeste GitHub ci-dessous décrivent le circuit historique pour les opérations manuelles. Elles ne sont pas des prérequis des outils natifs. Les deux circuits conservent les mêmes protections de publication et ne peuvent remplacer leurs éditions respectives.

## Correspondance obligatoire entre photographie et sujet — 8 décembre 2026

Pour chaque article, définir son sujet principal avant la recherche d’image. La photographie doit montrer directement la personne, l’entité ou l’événement qui constitue ce sujet principal. Un article centré sur une personne doit montrer cette personne, dont l’identité est confirmée par une source fiable et nommée. Ainsi, un article consacré à Kai Cenat doit montrer Kai Cenat : une image ou un logo de Twitch ne le remplace jamais.

Ne jamais substituer au sujet principal un logo de plateforme, de partenaire ou de sponsor, un stade, un bâtiment, une ville, un drapeau ou un autre visuel générique au seul motif d’un lien secondaire. Un tel élément convient uniquement lorsqu’il est lui-même le sujet principal explicite de l’article. Une légende honnête ne rend pas pertinente une image hors sujet.

Choisir une vraie photographie nette ; vérifier la source, l’identité, le contexte, les droits de réutilisation et la date de prise de vue disponible. Inspecter réellement l’image et ses cadrages ; les visages doivent rester visibles, nets et entiers dans les rendus utilisés. Identifier toute archive et son contexte réel dans les légendes de toutes les langues actives, sans lui attribuer l’événement rapporté. Préserver les crédits et les contrôles d’unicité existants.

Si aucune photographie adéquate, autorisée et vérifiée n’est disponible, conserver le candidat en brouillon, signaler précisément le manque et poursuivre la recherche ou réduire l’édition. Ne jamais compléter l’article avec une illustration hors sujet. Cette consigne remplace toute tolérance antérieure de visuel de repli ; les horaires, pauses, contrôles techniques et règles de révision humaine existants restent applicables.

## Visages et contrôle visuel du rendu final

Pour toute photographie de personnes, confirmer par la source et le contexte qu’il s’agit des bonnes personnes liées au sujet. Leurs visages doivent être **visibles, nets et entiers dans le rendu final**. Refuser un visage coupé, masqué, flou, trop petit ou déformé par un agrandissement artificiel. La règle s’applique aux couvertures, aux images du corps et à chaque composante d’un collage.

Avant les traductions, appeler `buzzeur_inspect_image` et examiner réellement l’original, les cadrages calculés d’article et de cartes sur **ordinateur et mobile**, ainsi que le fichier **OpenGraph**. Les limites sont détaillées dans [BUZZEUR_MCP.md](BUZZEUR_MCP.md) : ces vues ne sont pas des captures HTML ni Facebook. Un chargement HTTP réussi, une URL valide, une bonne définition du fichier ou un schéma valide ne prouvent pas la conformité. Un visage non conforme ou une inspection incomplète conserve le sujet non publié. Après inspection satisfaisante, recopier la preuve technique dans `photo.inspection` ; elle lie les octets et ne remplace pas la vérification éditoriale. Après publication humaine confirmée, relire les articles publics. Avant tout partage social déjà autorisé, contrôler séparément la correspondance du titre, du lien et de la photographie réellement servis ; aucun accès Facebook manquant ne doit suspendre la tâche de publication du site. Ne jamais prétendre qu’un aperçu Facebook inaccessible a été vu.

Préserver les droits, le dédoublonnage des images et la cohérence des légendes dans les trois langues. Sans image conforme à la correspondance obligatoire avec le sujet principal et aux contrôles visuels, conserver le brouillon ou réduire l’édition, en signalant le manque. Cette exigence conserve les horaires, pauses, circuits de publication et approbations humaines existants.

Un passage éditorial ne doit jamais créer, modifier, suspendre ou supprimer sa tâche planifiée. Un refus photo écarte le sujet concerné ; une capacité manquante produit un rapport `blocked` précis. Les pauses demandées par le propriétaire et les demandes réelles de connexion ou d’approbation restent respectées.

## Réglages et calendrier

L’agent externe se réveille chaque heure, fuseau America/Toronto. Les jours, la fréquence et l’heure de référence du portail déterminent les créneaux éditoriaux autorisés. La pause, le calendrier et le maximum de 1 à 15 articles sont contrôlés avant une nouvelle livraison. Les reprises déjà enregistrées restent idempotentes.

La configuration BUZZEUR existante est conservée : activation et région ne sont pas réinitialisées. Les anciens et nouveaux réglages utilisent la même version ; une sauvegarde concurrente renvoie 409. L’ancien accès public ne fournit que l’activation, la cible historique et la région courte. Le ton, la longueur, les thèmes, les notes, le calendrier et les sujets en préparation passent par la liaison privée.

Les quatre tons sont factuel, pédagogique, analytique et synthétique ; les trois longueurs sont court, standard et approfondi. Les préférences éditoriales ne suppriment jamais la vérification des faits, les droits des images, les trois versions linguistiques, le dédoublonnage ou les exclusions publicitaires manuelles. Les contrôles NASA/PULSE et Studio AI restent des opérations manuelles distinctes.

## Ancien circuit GitHub hébergé — historique, inactif pour les nouveaux passages

L’ancien circuit utilisait la tâche Sites « Publier BUZZEUR chaque heure » comme unique horloge en `America/Toronto`. Son `scheduled_for` devenait une heure UTC `YYYY-MM-DDTHH`, transmise par un commit `BUZZEUR clock YYYY-MM-DDTHH` sur `main` reprenant l’arbre de son parent sans modifier de fichier. Cette liaison clock/Actions est historique et ne doit plus être déclenchée pour les nouveaux passages MCP. Une reprise manuelle autorisée conserve le créneau et les rangs d’origine ; ne pas créer une seconde horloge.

Le workflow GitHub Actions **BUZZEUR · Édition horaire** et le client officiel `scripts/byrvox-agent-session.py` sont conservés pour le transport et les diagnostics historiques manuels. Ils ne constituent plus le circuit automatique actif. Le navigateur manuel reste disponible sur https://byrvox.today/agent-session?site=buzzeur. Le reçu du contrôle manuel du 28 novembre 2026 à 10 h 15, heure de Toronto, concerne cette session navigateur.

Le diagnostic de chaque échec doit préciser le canal effectivement utilisé, l’outil, l’heure du contrôle et l’erreur observée, sans secret ni données personnelles. Distinguer capacité absente, erreur de réseau, refus HTTP, session non autorisée et erreur de données. Ne pas recopier une panne d’un passage précédent comme si elle venait d’être vérifiée.

## Liaison manuelle du circuit historique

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

Pour les nouveaux brouillons IA, utiliser le circuit MCP privé décrit dans [BUZZEUR_MCP.md](BUZZEUR_MCP.md). Le client historique `scripts/publish-buzzeur.py` et `/api/buzzeur/newswire` restent réservés à la reprise de manifestes déjà publics, après relecture de la version du portail et arrivée de l’heure planifiée ; un commit ne vaut jamais révision humaine. La page https://byrvox.today/buzzeur-newswire?hour=YYYY-MM-DDTHH&count=N offre la livraison manuelle du même manifeste. N correspond au nombre réel d’articles, dans le plafond du portail. Même si un ancien libellé mentionne publier, le serveur importe désormais en `review` et ne reçoit aucun article arbitraire.

Vérifier le reçu `awaiting_review` et la file privée : il confirme uniquement un brouillon persistant. `recorded` s’interprète avec `originalStatus` ; compter séparément `duplicate`, `paused` et les rangs absents. Le flux public reste vide pour un brouillon en attente. Après publication humaine confirmée seulement, relire le registre et le flux public par HTTP, puis les trois versions actives `fr/en/es`, la photographie et le lien public de l’article. Les traductions historiques restent conservées. Si une vérification échoue, consigner le rang et garder la même heure pour la reprise ; ne pas compter le seul succès HTTP comme une publication.

Transmettre `completed`, `blocked` ou `skipped` selon le résultat, vérifier le reçu puis fermer la session. Même une édition sans article est signalée. Conserver le bilan public `report.json` selon le protocole, sans titres privés encore en préparation.

Un signal actif sans mise à jour pendant vingt minutes devient non confirmé ; les livraisons sont comptées uniquement à partir des reçus réellement enregistrés.

## API privées

- GET/PUT /api/newsroom/buzzeur/agent : consultation propriétaire/approbateur et modification propriétaire, sur le domaine éditeur ; PUT reçoit `{version,value}`.
- GET/POST /api/agent/buzzeur : lecture des consignes et comptes rendus de la session BUZZEUR ; autorisation temporaire par empreinte GitHub, Authorization Bearer et X-BUZZEUR-Edition.
- Une modification du calendrier au portail ne réécrit pas le réveil externe horaire : elle règle les passages éditoriaux autorisés.
