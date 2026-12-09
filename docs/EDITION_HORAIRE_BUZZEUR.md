# Rédaction et publication BUZZEUR

## Titres accrocheurs et classement précis — 8 décembre 2026

Appliquer les [critères éditoriaux du propriétaire](CRITERES_EDITORIAUX_MEDIAS.md) avant chaque sélection, rédaction, traduction et correction autorisée. Le titre met en avant le sujet, l’action et le fait le plus fort vérifié ; un ton factuel ne signifie pas une accroche fade. Préserver les devises, plafonds, attributions et contestations qui changent le sens. Ne pas masquer une annonce forte derrière une question pratique secondaire.

Définir le sujet principal et l’angle avant le titre, la rubrique, les tags et la photo. Choisir la rubrique existante la plus précise et justifier chaque tag par le contenu réel. Pour BUZZEUR, les tags alimentent aussi les rubriques publiques : Pop culture est réservé à la culture populaire contemporaine et au divertissement, jamais un repli pour patrimoine, histoire, musée, sciences ou environnement. Ne pas déplacer artificiellement ces sujets vers Buzz ou Insolite.

Les critères consolidés comprennent les photos fidèles au sujet principal, leurs droits et cadrages, la vérification et l’originalité des textes, les traductions intégrales et la cohérence des aperçus sociaux. Ils complètent les protocoles propres aux médias et ne modifient pas les règles de révision, de publication ni de publicité ci-dessous.

## Révision humaine — règle prioritaire du 7 décembre 2026

La veille, la recherche, la rédaction et les traductions restent automatiques. Tout nouveau contenu généré par IA est enregistré en **review**, en attente d’une véritable révision humaine de la version et de chaque langue à publier, titres, résumés, textes alternatifs et légendes compris. Les contrôles d’un agent, `verified:true`, un commit GitHub, une préparation MCP et les anciens champs `approved_by` ne constituent jamais cette révision. Ne jamais inventer une identité, une signature ou un événement d’approbation humaine.

Avant toute livraison, le contexte serveur doit exposer `publicationPolicy.humanReviewRequired:true`, `agentCanApprove:false` et `deliveryCreates:"review"`. Si ce marqueur manque, conserver la proposition privée et signaler le déploiement incomplet ; ne pas appeler un ancien publieur. Le reçu **awaiting_review** confirme uniquement un brouillon persistant. Un reçu **recorded** doit être interprété avec `originalStatus` ; **duplicate** ne prouve pas une publication. Un passage avec zéro publication est normal et doit être signalé sans forcer de quota.

La publication se fait par la rédaction authentifiée dans Rockhaven One après la révision réelle. Les créneaux de l’agent règlent la préparation ; aucun ordonnanceur de publication différée validée par un humain n’a été identifié dans cette version. Ne pas prétendre qu’un `plannedFor`, un manifeste ou une préparation programme une publication. Si un tel circuit est ajouté, il devra vérifier la preuve humaine de la version et de la langue effectivement publiées. L’admissibilité **AdSense est distincte** et ne doit jamais empêcher la publication d’un contenu validé éditorialement.

L’apport du média doit être identifiable au-delà de la source : comparaison documentée, chronologie vérifiée, explication ou conséquences utiles. Éviter les simples reformulations de tweets, dépêches et communiqués ; séparer faits, interprétations et éléments non confirmés. Privilégier les sources primaires et vérifier l’indépendance des confirmations. Comparer les doublons dans chaque média et entre BYRVOX et BUZZEUR, sans modifier ADN. Ne pas ajouter du remplissage pour atteindre une longueur.

BUZZEUR est le média de divertissement de BYRVOX : insolite, culture pop, stars, musique, web, animaux et petits bonheurs. Le mandat actuel maintient un agent de recherche et de préparation, avec le plafond enregistré au portail. Les nouvelles productions attendent une révision humaine réelle avant publication. Ne jamais inventer une actualité ou ajouter du remplissage pour atteindre un quota.

**Circuit automatique depuis 0.44.0 :** utiliser les outils privés décrits dans [BUZZEUR_MCP.md](BUZZEUR_MCP.md). `buzzeur_get_context` fournit l’heure, les consignes, le calendrier, le plafond réellement enregistré et le schéma exact. L’édition vérifiée est préparée dans le stockage privé puis livrée avec ces outils. Les références GitHub et HTTP ci-dessous restent la documentation du circuit historique manuel ; elles ne bloquent pas le circuit natif.

- Site public : https://buzzeur.byrvox.today/
- Portail : https://rockhavenone.noventra.ca/admin?site=buzzeur (section BUZZEUR).
- Configuration publique de l’agent : https://byrvox.noventra.ca/api/buzzeur/config
- Articles publiés : https://byrvox.noventra.ca/api/buzzeur/feed?lang=fr&limit=200
- Registre : https://byrvox.noventra.ca/api/buzzeur/newswire
- Source approuvée : dépôt GitHub `bv7k5ht77g-hue/BYRVOX`, branche `main`, répertoire **`buzzeur-newswire/` uniquement**.

Les tables, médias, réglages et éditions de BUZZEUR sont indépendants de ceux de BYRVOX. Ne pas modifier les articles, le code, l’automatisation ou les déploiements BYRVOX lors d’un passage courant. Aucune republication du code du site n’est nécessaire pour livrer des articles.

## Suivi privé dans le portail

Depuis le 28 novembre 2026, commencer le passage par [AGENT_BUZZEUR.md](AGENT_BUZZEUR.md). Lire les consignes privées et signaler les étapes réelles dans l’espace Agent BUZZEUR. Le portail règle la pause, les créneaux, le plafond, le ton, la longueur, les zones et les thèmes. Le plafond initial reste quinze ; appliquer la valeur effectivement enregistrée. Une configuration privée lue et validée remplace le contrôle de la configuration publique pour ce passage. Le contexte MCP privé fournit cette configuration aux passages actifs. La session HTTP du workflow historique reste documentée pour les opérations manuelles et diagnostics autorisés.

## Commencer un passage

1. Utiliser l’heure UTC fournie par `buzzeur_get_context`, ou l’heure déjà retenue pour une reprise, comme identifiant `YYYY-MM-DDTHH`. L’unique réveil actif utilise `America/Toronto` et le circuit MCP privé ; ne plus émettre de commit `BUZZEUR clock` ni déclencher une seconde horloge GitHub Actions. Le `scheduled_for` et les anciens commits clock restent des repères historiques. En cas de reprise, conserver l’identifiant et les rangs existants.
2. Lire les consignes privées selon AGENT_BUZZEUR.md. Si `settings.value.enabled` est `false` ou `due` est `false`, signaler `skipped` puis s’arrêter. Si les consignes sont inaccessibles, signaler l’obstacle sans supposer l’agent actif. Respecter `settings.value.regionPriority`, les thèmes, le ton, la longueur et `maxArticles` effectivement enregistrés.
3. Lire le registre, le flux français (avec pagination) et les manifestes récents sur GitHub. Vérifier les doublons par événement, URL de source principale et titre, au minimum sur les dernières 72 heures. Un sujet ancien ne redevient publiable qu’avec un développement substantiel, explicitement expliqué et doté d’une source précise nouvelle.
4. Vérifier que le connecteur GitHub peut lire et écrire dans le dépôt approuvé. Ce droit concerne le transport historique et ne constitue aucune approbation humaine ; il n’est pas nécessaire au circuit MCP privé. Ne stocker aucun jeton, mot de passe ou cookie dans les fichiers, les instructions ou les rapports.

### Accès historique à la liaison HTTP, au registre et à la livraison

Pour un diagnostic ou une reprise manuelle du circuit historique, ouvrir sur GitHub Actions la session HTTP officielle avec `scripts/byrvox-agent-session.py --media buzzeur --hour YYYY-MM-DDTHH` et suivre [AGENT_BUZZEUR.md](AGENT_BUZZEUR.md). Le secret reste en mémoire du client. Garder les préférences et les sujets en préparation hors des journaux publics. Respecter tout refus 401/403. Si les consignes sont inaccessibles, consigner l’étape, l’outil et l’erreur observée, puis terminer.

En mode diagnostic, lire la configuration et obtenir le reçu `manual-check` dans la même session, puis la fermer. Le contrôle s’arrête avant la veille, la rédaction du manifeste et la livraison. En mode édition, employer `origin=automation`. Le portail fixe `enabled`, `due` et le plafond effectif de 1 à 15. Relire la version avant livraison. Si elle a changé ou si le portail renvoie 409, relire les consignes et adapter l’édition avant de poursuivre.

Lire le registre https://byrvox.today/api/buzzeur/newswire et le flux français paginé https://byrvox.today/api/buzzeur/feed?lang=fr&limit=200 par HTTP. Les opérateurs disposent également de la page manuelle https://byrvox.today/agent-session?site=buzzeur.

## Veille demandée

À chaque passage, effectuer des recherches récentes et ciblées dans les langues pertinentes. Couvrir plusieurs zones et faire tourner les priorités pour que les territoires moins médiatisés apparaissent aussi dans les éditions successives. Une édition de quinze articles ne peut pas représenter tous les lieux simultanément. Consigner les zones réellement consultées et celles représentées, sans prétendre avoir vérifié une source qui n’a pas été ouverte.

| Zone | Territoires et villes suivis |
| --- | --- |
| États-Unis | Floride, Broward County et Fort Lauderdale, Orlando, New York, Boston et Massachusetts, Texas, Ohio, autres États ; Zone 51 dans le Nevada |
| Canada | Canada, Québec et Ontario, avec attention aux médias locaux |
| Europe | France, Paris, Espagne, Allemagne, Pays-Bas, Suède, Pologne, Russie, Royaume-Uni, Londres, Bratislava en Slovaquie, autres pays européens |
| Asie | Pakistan, Ouzbékistan, Corée du Nord et autres régions pertinentes |
| Océanie | Australie, Nouvelle-Zélande et territoires du Pacifique |
| Caraïbes et Amériques | République dominicaine, Jamaïque, Martinique, Guadeloupe, Belize, autres territoires caribéens et Brésil |
| Thèmes transversaux | Découvertes insolites, animaux, culture pop, personnalités publiques, petites histoires du quotidien, OVNI/PAN/UAP et recherche sur la vie extraterrestre |

Privilégier les faits des dernières heures puis des dernières 24 à 48 heures, selon les fuseaux et les sources locales. Consulter médias locaux reconnus, institutions, musées, universités, observatoires, autorités municipales et annonces originales. Une exposition, une découverte ancienne ou un dossier explicatif peut être intéressant, mais doit garder ses dates réelles et être présenté comme tel. Les archives ne constituent pas artificiellement quinze nouveautés quotidiennes.

## People, hits et événements : priorités permanentes

La ligne BUZZEUR réunit insolite, people (« gossip ») vérifié, culture pop et musique populaire internationale. Suivre les scènes dominicaine, haïtienne et de ses diasporas, américaine, française, brésilienne, allemande, arabes et coréenne, dont la K-pop. Conserver l’attention au kompa, à la Caraïbe, à Joé Dwèt Filé, à Michaël Brun/BAYO et aux collaborations latino. Ces thèmes complètent la veille insolite internationale.

### Répartition éditoriale

Faire tourner les artistes, pays, genres et angles d’une édition à l’autre. Dans la limite de quinze articles au maximum, viser jusqu’à cinq sujets people si des faits nouveaux documentés le permettent et réserver plusieurs places à la musique et aux événements. Aucune édition n’a à représenter toutes les scènes simultanément. Le nombre est un objectif : ne pas produire de doublon, de rumeur ou de remplissage. Un article peut croiser plusieurs thèmes. Rechercher aussi dans les langues locales pour ne pas limiter la sélection aux artistes déjà très couverts par les médias anglophones ou francophones.

### People et gossip

Partir de déclarations publiques, annonces des artistes ou représentants, apparitions, œuvres, collaborations, récompenses et anecdotes vérifiables. Attribuer chaque information et conserver la différence entre une annonce, une réaction et une information non confirmée. Écarter les accusations privées, insinuations et romances ou conflits inventés ; plusieurs reprises d’une rumeur ne la confirment pas. Un titre accrocheur ne doit pas dépasser les preuves disponibles.

### Hits, mégahits et nostalgie

Couvrir les titres qui progressent, les chansons qui cartonnent, les grands succès de catalogue, les seuils de vues et les rétrospectives originales. Pour qualifier un succès actuel, préciser le classement ou la mesure, le territoire, la période et la source. Distinguer les vues d’une vidéo précise, les vues agrégées, les écoutes, les ventes, les certifications et les trophées. Pour un milliard ou plusieurs milliards de vues, ouvrir le compteur ou l’annonce officielle de la plateforme et consigner la date de vérification ; ne jamais additionner arbitrairement versions, remixes et vidéos. Aucun compteur ne doit être inventé ou présenté comme actuel sur la base d’une vieille capture.

Les dossiers nostalgie indiquent la période réelle et l’angle rétrospectif. Ne pas présenter une ancienne sortie comme une nouveauté. Vérifier titre, orthographe, tous les interprètes crédités, date de sortie initiale et date du clip : elles peuvent différer selon les pays. La sélection demandée le 27 novembre 2026 (Gangnam Style, Balada, Hangover, Party Rock Anthem, Replay, Down, Do You Remember, Whatcha Say, Kiss Me Thru the Phone, What You Got, Airplanes, Stereo Hearts et Mirrors) couvre 2008–2013, environ treize à dix-huit ans avant 2026, et non uniformément dix à quinze ans. Elle ne constitue pas une liste de titres tous milliardaires. Ne pas recopier les paroles.

### Albums, singles, tournées et événements

Suivre albums et singles à venir, tournées annoncées, grands concerts, festivals, événements musicaux et culturels, ainsi que les bilans de tournées passées. Vérifier date, ville, salle, artiste, organisateur et état de l’annonce auprès de l’artiste, du label, du promoteur, de la salle ou de la billetterie officielle. Distinguer nouvel album, réédition, sortie numérique, édition physique, simple teaser et date confirmée. Ne pas prédire qu’une chanson sera un tube. Rechercher les reports, annulations et changements de distribution avant livraison.

Pour un bilan, distinguer dates annoncées et concerts effectivement tenus. Ne pas inventer fréquentation, recettes, bénéfices ou concerts complets ; attribuer les chiffres documentés et préciser leur périmètre. Une recette brute ne représente pas le revenu personnel de l’artiste. Les réactions du public doivent être attribuées sans transformer quelques publications en opinion générale.

Couvrir le Super Bowl sous ses angles événement, spectacle de la mi-temps, artistes, musique et culture pop. Vérifier l’édition, la date, le stade, le programme et les artistes auprès de la NFL, de l’organisateur ou des partenaires officiels. Séparer annonces confirmées, rumeurs et rétrospectives ; ne pas réutiliser la programmation d’une ancienne édition comme celle de la prochaine.

### Continuité et corrections

Conserver les faits vérifiés précédemment : « Una Locura » appartient à ENOC (2020) et réunit Ozuna, J Balvin et Chencho Corleone. L’édition BAYO du 22 novembre 2026 s’est tenue à Little Haiti, dans la ville de Miami ; ne pas la déplacer dans la municipalité de North Miami.

Les articles déjà publiés gardent leur identifiant et leur date. Corriger un fait existant à partir de nouvelles preuves par le portail et son historique ; l’agent ne remplace pas une correction manuelle et ne republie pas un ancien sujet comme s’il était nouveau. Les trois versions intégrales, les sources, les photos réelles réutilisables et leurs légendes restent obligatoires pour tous ces formats.

## Vérifier et écrire

- Ouvrir les sources, vérifier lieu, date de l’événement, date de publication, noms, chiffres et contexte. Privilégier la source primaire et chercher une confirmation indépendante. Deux reprises d’une dépêche, deux communiqués du même organisme, ou un communiqué et l’étude qu’il présente ne constituent pas deux confirmations indépendantes. Si une information non controversée repose sur une annonce officielle, l’attribuer clairement et ne pas affirmer davantage que la source.
- Écarter les rumeurs privées, accusations non étayées, canulars présentés comme des faits, humiliations et détails personnels sans intérêt public. Pour les stars, privilégier événements publics, œuvres, annonces confirmées et anecdotes documentées.
- Pour les extraterrestres, la Zone 51 et les UAP, distinguer observation, identification, hypothèse, témoignage, légende et fiction. « Non identifié » ne signifie pas « extraterrestre ». Ne pas transformer une étude chimique, un effet de perspective ou une déclaration invérifiable en preuve de vie alien. Les sources gouvernementales ou locales, notamment en Corée du Nord et en Russie, doivent être contextualisées et recoupées lorsque les faits sont contestés.
- Rédiger un titre précis et vivant, un résumé et au moins quatre paragraphes originaux en français. Appliquer la longueur `articleLength` enregistrée dans le portail et rappelée par le contexte. Les citations éventuelles restent brèves, exactes et attribuées. Les liens vers les sources accompagnent l’article ; ne pas reproduire un article de presse.
- Traduire intégralement en **anglais et espagnol**. Les trois versions conservent les mêmes faits, dates, réserves, sources et identifiants. Traduire aussi les textes alternatifs et légendes. L’italien, le chinois simplifié, le coréen, le russe, l’arabe et le swahili sont retirés des nouvelles éditions ; leurs versions historiques restent conservées. Ne pas afficher de français sous une étiquette de langue différente et ne pas publier une traduction tronquée pour finir le quota.

Le retrait du swahili (`sw`) au 1er décembre 2026 et l’ancien contrat à huit langues restent des étapes historiques. Depuis la migration du 4 décembre, les nouvelles productions utilisent uniquement `fr/en/es`. Les anciens manifestes, reçus et traductions restent immuables et conservés ; ne pas réétiqueter une ancienne édition pour contourner son contrat. Les liens d’archives servent seulement une traduction complète réellement disponible.

## Photographies et droits

Chercher d’abord une photographie réelle du fait précis. À défaut, choisir une photo pertinente du sujet dans le même contexte et privilégier la prise de vue la plus récente lorsque la date compte. Vérifier l’image à taille lisible et sa page d’origine. Ne pas prendre la date de republication pour la date de prise de vue.

Consigner auteur, source, licence, lien de licence et contexte réel. Les archives et images d’illustration doivent être clairement décrites dans les trois langues. Une girafe adulte d’un autre zoo ne devient pas la girafonne de l’article ; la photo d’un musée n’est pas celle du fossile. Ne pas générer ou retoucher une fausse photo d’actualité. Une image trouvée sur le Web n’est pas automatiquement réutilisable. Si aucun visuel adéquat n’est publiable, remplacer le sujet ou réduire l’édition.

Les nouveaux brouillons conservent leurs photographies dans le circuit privé MCP, avec les références et preuves d’inspection requises par [BUZZEUR_MCP.md](BUZZEUR_MCP.md), sans dépôt public. Dans le transport historique seulement, les fichiers JPEG, PNG ou WebP de huit Mio maximum se trouvent sous `buzzeur-newswire/<hour>/media/`. Privilégier une largeur adaptée à la lecture Web. Les fichiers sont ensuite copiés dans le stockage BUZZEUR, avec une adresse indépendante du dépôt GitHub. Aucun code publicitaire, traceur ou script externe ne doit être inclus dans un article.

## Manifeste historique et préparation privée

Les nouveaux brouillons passent par `buzzeur_prepare_edition` puis `buzzeur_deliver`, sans contenu sur le dépôt public. Les manifestes historiques restent au chemin `buzzeur-newswire/YYYY-MM-DDTHH/edition.json` sur `main`. Une écriture sur `main` ne constitue jamais une approbation éditoriale humaine. Utiliser les outils GitHub autorisés et préserver la dernière tête de branche ; en cas de conflit, relire la branche et rebaser les nouveaux fichiers sans écraser les autres éditions.

```json
{
  "hour": "YYYY-MM-DDTHH",
  "settingsVersion": 1,
  "articles": [{
    "eventKey": "identifiant-stable-et-unique",
    "category": "insolite",
    "tags": ["buzz"],
    "publishedAt": "YYYY-MM-DD",
    "eventDate": "YYYY-MM-DD",
    "readMinutes": 2,
    "verified": true,
    "sources": [{"title": "Titre de la source", "publisher": "Organisme", "url": "https://...", "publishedAt": "YYYY-MM-DD"}],
    "photo": {"download": "media/image.jpg", "sourceUrl": "https://...", "credit": "Auteur et contexte", "license": "Licence", "licenseUrl": "https://..."},
    "translations": {
      "fr": {"title": "Titre", "excerpt": "Résumé", "body": ["Paragraphe 1", "Paragraphe 2", "Paragraphe 3", "Paragraphe 4"], "alt": "Description réelle de l’image", "imageCredit": "Auteur, contexte et date de la photo"},
      "en": {}, "es": {}
    }
  }]
}
```

Les objets vides ci-dessus expliquent la structure : ils doivent tous être remplis avant publication. `eventKey` devient l’identifiant public, en minuscules ASCII et tirets, de 3 à 130 caractères. `publishedAt` est la date de publication à Toronto ; `eventDate` est facultatif et conserve la date réelle du fait. Les références acceptent une date ISO ou un horodatage ISO avec fuseau. Les sources et licences doivent utiliser HTTPS, sans identifiants dans les URL.

Rubriques autorisées : `buzz`, `stars`, `insolite`, `pop-culture`, `petits-bonheurs`, `videos`, `internet-memes`, `mode-looks`, `musique`, `cine-series`, `tele-realite`, `animaux`, `love-relations`.

Les suffixes `-initial-1`, `-initial-2` et `-lancement` sont réservés à l’amorçage autorisé du site, jamais aux quotas horaires courants. Le serveur accepte une livraison dans les 72 heures suivant l’heure UTC. La tâche conserve les corrections manuelles : un identifiant ou une source principale déjà présent n’est pas réécrit par l’agent, y compris après retrait.

## Livrer et relire un manifeste historique

Le livreur historique utilise `scripts/publish-buzzeur.py`. La page https://byrvox.today/buzzeur-newswire?hour=YYYY-MM-DDTHH&count=N reste disponible pour une reprise manuelle du même manifeste déjà public, avec ses rangs et le nombre réel d’articles dans le plafond autorisé. Sa présence sur `main` ne prouve aucune révision humaine. Signaler les étapes et le résultat via la liaison privée avant de fermer la session.

Pour reprendre un manifeste historique déjà public, après avoir vérifié son contenu sur `main` et le contrat `publicationPolicy` courant :

1. Envoyer `POST https://byrvox.noventra.ca/api/buzzeur/newswire` avec `Content-Type: application/json` et `{"hour":"YYYY-MM-DDTHH","rank":N}` pour chaque rang, du dernier au premier. Le serveur lit exclusivement les fichiers du dépôt approuvé ; ce point d’entrée n’accepte aucun texte arbitraire ni secret de session.
2. Le serveur contrôle de nouveau l’état activé/en pause et valide sources, trois langues, photo et taille. Il conserve les articles et images dans les tables et le stockage dédiés BUZZEUR. `awaiting_review` signifie un nouveau brouillon privé, `duplicate` ou `recorded` une reprise déjà traitée, `no_entry` un rang absent et `paused` un arrêt demandé par l’éditeur. Vérifier la réponse JSON ; un simple succès HTTP ne prouve pas une nouvelle publication.
3. En cas d’interruption réseau ou d’erreur temporaire 503, réessayer le même rang sans changer son contenu. Une erreur 400/422 demande une correction de données, pas une boucle de tentatives. Les manifestes peuvent être mis en cache jusqu’à une minute. Un conflit GitHub demande de relire la branche. Ne contourner aucune limite ni aucun contrôle d’accès.
4. Après publication humaine confirmée seulement, relire le registre puis les trois versions actives de chaque article dans le flux public, par exemple `/api/buzzeur/feed?lang=fr&id=<eventKey>`. Vérifier les sources et la photographie, et ouvrir le lien public `https://buzzeur.byrvox.today/article/?id=<eventKey>&lang=fr`. Compter une publication après cette confirmation et la réussite des relectures ; `awaiting_review` n’est pas une publication. Consigner séparément `duplicate`, `recorded` avec `originalStatus`, `paused`, `no_entry` et les vérifications incomplètes. Les 25 articles historiques conservent leur ancien chemin et leurs traductions conservées.
5. Consigner dans `buzzeur-newswire/<hour>/report.json` l’heure, les zones consultées, les sources publiques, les publications réellement obtenues, les doublons et obstacles. Garder les titres, angles, textes et raisons privées de sélection ou d’écart des brouillons non publiés dans le compte rendu privé. Si aucun sujet n’est suffisamment prêt, écrire un rapport sans inventer de manifeste vide. Le portail conserve également le journal des opérations réellement effectuées.

La préparation ne requiert aucune session interactive au portail ; la publication exige en revanche une révision humaine réelle dans le circuit authentifié. Le transport GitHub ou MCP ne remplace pas cette décision. En cas de connexion GitHub manquante ou d’accès refusé, conserver les brouillons et signaler l’action nécessaire au lieu de prétendre avoir publié.
