# Préparation automatique et révision humaine BUZZEUR

## Révision humaine — règle prioritaire du 7 décembre 2026

La veille, la recherche, la rédaction et les traductions restent automatiques. Tout nouveau contenu généré par IA est enregistré en **review**, en attente d’une véritable révision humaine de la version et de chaque langue à publier, titres, résumés, textes alternatifs et légendes compris. Les contrôles d’un agent, `verified:true`, un commit GitHub, une préparation MCP et les anciens champs `approved_by` ne constituent jamais cette révision. Ne jamais inventer une identité, une signature ou un événement d’approbation humaine.

Avant toute livraison, le contexte serveur doit exposer `publicationPolicy.humanReviewRequired:true`, `agentCanApprove:false` et `deliveryCreates:"review"`. Si ce marqueur manque, conserver la proposition privée et signaler le déploiement incomplet ; ne pas appeler un ancien publieur. Le reçu **awaiting_review** confirme uniquement un brouillon persistant. Un reçu **recorded** doit être interprété avec `originalStatus` ; **duplicate** ne prouve pas une publication. Un passage avec zéro publication est normal et doit être signalé sans forcer de quota.

La publication se fait par la rédaction authentifiée dans Rockhaven One après la révision réelle. Les créneaux de l’agent règlent la préparation ; aucun ordonnanceur de publication différée validée par un humain n’a été identifié dans cette version. Ne pas prétendre qu’un `plannedFor`, un manifeste ou une préparation programme une publication. Si un tel circuit est ajouté, il devra vérifier la preuve humaine de la version et de la langue effectivement publiées. L’admissibilité **AdSense est distincte** et ne doit jamais empêcher la publication d’un contenu validé éditorialement.

L’apport du média doit être identifiable au-delà de la source : comparaison documentée, chronologie vérifiée, explication ou conséquences utiles. Éviter les simples reformulations de tweets, dépêches et communiqués ; séparer faits, interprétations et éléments non confirmés. Privilégier les sources primaires et vérifier l’indépendance des confirmations. Comparer les doublons dans chaque média et entre BYRVOX et BUZZEUR, sans modifier ADN. Ne pas ajouter du remplissage pour atteindre une longueur.

Depuis Rockhaven One 0.44.3, la tâche éditoriale hébergée utilise les sept outils MCP privés du site BYRVOX/Rockhaven One. Le site public BUZZEUR et ses tables existantes restent les mêmes. Le transport ne donne aucun accès éditorial à BYRVOX ou ADN.

## Accès et exploitation

Sites fournit les en-têtes d’identité vérifiée sur `POST /mcp`. Toute exécution d’outil exige un `oai-authenticated-user-id` non vide et un `oai-authenticated-user-email` correspondant exactement à l’adresse propriétaire configurée dans `BUZZEUR_MCP_OWNER_EMAIL` (normalisation de casse et d’espaces seulement). Sans configuration ou sans identité correspondante, les outils refusent avant tout accès aux données. L’adresse est une variable de production, jamais une valeur enregistrée dans ce dépôt.

La découverte MCP est stateless, avec `server/discover`, `tools/list` et `tools/call` au protocole 2026-07-28 ; `initialize` est également pris en charge. Les schémas et noms d’outils sont publics, mais aucun contexte, manifeste ou article privé ne l’est. Les réponses utilisent `private, no-store`.

L’automatisation ChatGPT existante constitue l’unique réveil horaire, à la minute 10 en `America/Toronto` depuis la synchronisation du 4 décembre 2026 à 02:44:10 UTC. Elle effectue la recherche, la rédaction et les traductions avec ses capacités de veille. Elle n’émet plus de commit `BUZZEUR clock` et ne dépend ni du navigateur ni du moteur local Qwen. Le workflow GitHub historique est conservé pour des commandes manuelles distinctes ; ne pas créer une seconde horloge éditoriale.

## Passage courant

1. Appeler `buzzeur_get_context` sans heure pour obtenir l’heure UTC serveur, ou avec l’heure déjà retenue pour reprendre une édition. Appliquer `settings.value`, `settings.version`, `due`, le calendrier Toronto et le plafond enregistré. Si la pause ou le calendrier interdisent le passage, consigner `skipped` et s’arrêter.
2. Lire les articles des 72 dernières heures. Tant que `deduplication.hasMore` vaut vrai, rappeler le contexte avec la même `hour` et `recentOffset=deduplication.nextOffset`. Dédupliquer les sujets par événement, titre et source principale, dans BUZZEUR et avec les publications BYRVOX de `otherMediaArticles`. Cette liste ne révèle aucun brouillon BYRVOX. La livraison applique aussi les protections sur tout le catalogue, y compris les retraits.
3. Vérifier les faits, les sources ouvertes, les dates et les droits de chaque photographie. Avant les traductions, appeler `buzzeur_inspect_image({id:eventKey,photo})`, regarder réellement les blocs image retournés, puis conserver `metadata.inspection` inchangé dans `photo.inspection` uniquement si la photographie convient. Une réponse incomplète ou un visage non conforme écarte ce candidat. Rédiger et relire les trois versions `fr,en,es`. Les traductions historiques restent conservées ; aucune nouvelle édition ne doit en générer. Le plafond n’est pas un quota à remplir.
4. Envoyer `buzzeur_report` aux étapes réellement atteintes, avec l’heure et la version lues. Les plans restent privés. Ne pas envoyer de raisonnement interne ou de secret.
5. Appeler `buzzeur_validate_edition` avec le manifeste complet. La validation contrôle le schéma, les langues, longueurs, dates et URL ; elle ne remplace pas la vérification éditoriale des faits et des droits. Corriger toutes les erreurs avant préparation. Le schéma exact figure dans les outils et dans `protocol.editionSchema` du contexte.
6. Relire le contexte puis appeler `buzzeur_prepare_edition` avec le manifeste et `settingsVersion`. L’écriture enregistre une préparation d’agent liée au propriétaire ; elle ne vaut aucune révision humaine et ne publie aucun article. Une heure est réservée à un seul manifeste, dont le contenu et la version de consignes deviennent immuables.
7. Appeler `buzzeur_deliver` pour chaque rang du dernier au premier, avec la même heure et la même version. En cas d’interruption, reprendre ce rang. `awaiting_review` confirme un brouillon persistant dans le CMS privé, pas une publication ; `recorded` confirme une reprise et expose `originalStatus` ; `duplicate` ne compte pas comme nouvel article. Un refus ou une pause n’est pas un succès.
8. Terminer par un rapport exact distinguant brouillons en attente, reprises, doublons et obstacles. Après publication humaine confirmée seulement, appeler `buzzeur_read_article` pour les trois langues et vérifier le texte, les sources, le lien public et `imageAvailable`. Un passage sans publication doit être présenté comme tel.

## Inspection et limites

L’inspecteur fournit l’original JPEG/PNG et treize cadrages calculés représentatifs des vues article, une, cartes et recherche à 1 440 et 390 pixels, pour les trois langues actives. En mode code, présenter chaque bloc MCP image avec `image(bloc)` ; sérialiser du base64 dans `text()` ne permet pas de voir les pixels. Le WebP et les PNG dont l’orientation eXIf n’est pas prise en charge restent incomplets.

`complete:true` signifie que les pixels et cadres demandés sont fournis, pas que les visages ou les droits sont approuvés. Les titres, superpositions, effets de survol, autres largeurs et l’interface Facebook ne sont pas capturés. Examiner l’identité et le contexte avec une source fiable et nommée. Un cadre problématique impose une autre photo ou l’abandon du candidat, sans contourner le contrôle.

Le marqueur public `/editorial-image-framing.json` doit annoncer `buzzeur-photo-frames-20261204-v1`. La version de package du frontend est informative : un patch qui conserve la même géométrie ne casse pas l’inspection. Ce marqueur prévient l’usage des nouvelles règles avant leur déploiement ; il ne constitue pas une capture de page.

La preuve lie `id`, `eventKey`, `imageReference`, `contentSha256`, `renderVersion` et `inspectedAt`. La préparation privée l’intègre au manifeste immuable (`inspectionVersion:1`). La livraison retélécharge la référence autorisée, relit les permissions et compare l’empreinte avant stockage. Une modification des octets bloque ce manifeste ; ne pas l’écraser ni réétiqueter ses consignes. Les anciennes éditions restent lisibles mais ne sont pas reprenables sans ce contrat.

L’acquisition conserve les hôtes autorisés, un agent HTTP explicite, une taille maximale et un délai qui couvre le corps. Aucun proxy, cookie, redirection ou contournement d’un refus distant n’est ajouté. Le décodage JPEG/PNG et les sorties sont bornés ; les flux PNG sont contrôlés avant décompression complète. Le refus photographique est un incident du sujet ou du passage, pas une autorisation de suspendre la programmation.

La publication du site ne dépend pas d’une session Facebook personnelle. Avant un partage social déjà autorisé, vérifier séparément les métadonnées réellement servies et leur correspondance avec l’article. Ne jamais présenter une simulation comme une capture Facebook ni renvoyer un résultat social incertain.

## Reprises et changements de consignes

Une reprise de `prepare` avec les mêmes données normalisées est idempotente. Toute donnée différente sous la même heure produit un conflit 409. Une nouvelle version de consignes ne peut pas promouvoir silencieusement un ancien manifeste : si elle change après préparation, consigner le blocage et préparer un travail réévalué dans un nouveau créneau autorisé, en dédupliquant les rangs déjà publiés.

Une heure qui possède déjà des reçus du circuit GitHub ne peut pas recevoir un nouveau manifeste privé. Inversement, l’API publique `/api/buzzeur/newswire` ne peut livrer une édition privée. Des gardes SQL atomiques empêchent une ancienne livraison GitHub en vol de gagner la course après la préparation privée.

## Données et migration

`buzzeur_prepared_editions` conserve heure, empreinte SHA-256 du JSON canonique, manifeste, version de consignes, identité d’accès et date de préparation. Les noms historiques `approved_by`/`approved_at` n’attestent aucune révision humaine. Aucun outil ne modifie une édition existante. Les articles continuent d’utiliser `buzzeur_articles`, les photographies le stockage BUZZEUR et les reçus `wire:<heure>:<rang>`.

La migration `0030_buzzeur_private_editions` crée cette table et remplace uniquement la phrase historique exacte « Neuf versions complètes… swahili. » par les huit langues alors actives dans les consignes enregistrées. Elle incrémente leur version et ajoute un événement privé sans réinitialiser la pause, le plafond, la région ou les autres notes.

## Vérification technique

Après build du Worker : `node --test tests/buzzeur-mcp.test.mjs tests/buzzeur-image-inspection.test.mjs`. Les tests utilisent uniquement des identités, articles et bases isolés. Ils couvrent l’authentification, les validations, l’immuabilité, les reprises, la pause, le plafond, les versions, la lecture des trois langues actives, des anciennes traductions réellement disponibles et des images, les collisions avec GitHub et la migration ciblée.

## Migration des langues — 0.44.4

La migration `0031_active_media_languages` fixe les consignes BUZZEUR à `fr/en/es` et ADN à `fr/ht/en/es`. Elle préserve tous les autres réglages et incrémente chaque version existante : une édition BUZZEUR préparée à huit langues reste archivée et devient non reprenable. Ne pas modifier son manifeste, son heure ou son empreinte pour le relivrer. Préparer les nouveaux sujets dans un nouveau créneau autorisé.

Les feeds BUZZEUR généraux acceptent uniquement `fr/en/es`. Une requête avec `id` accepte aussi `it/zh/ko/ru/ar` lorsqu’une traduction complète existe ; sinon `articles` est vide. Chaque article expose `contentLanguage` et `availableLanguages` exacts, sans repli silencieux vers le français. Le swahili reste conservé en stockage. Les sauvegardes et restaurations de l’éditeur préservent les anciennes traductions absentes du formulaire.
