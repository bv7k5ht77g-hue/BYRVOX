# TAKTIBOOM dans Rockhaven One

Version du portail : 0.35.2. Version du runtime TAKTIBOOM : 5.61.0.

## Accès

Ouvrir `https://rockhavenone.noventra.ca/admin?site=taktiboom&section=dashboard` avec le compte propriétaire du portail. TAKTIBOOM figure aussi dans le sélecteur des sites. Les rôles de contributeur et d’approbateur des rédactions ne donnent pas accès aux contrôles sportifs.

La session privée de Rockhaven One autorise le serveur du portail à appeler le runtime TAKTIBOOM. Les identités ChatGPT propres aux deux sites ne sont jamais assimilées ; les cookies du navigateur ne sont pas transmis à l’autre application.

## Commandes

| Rubrique | Usage |
| --- | --- |
| Vue d’ensemble | Versions, état des modèles, connexions et derniers travaux. |
| Modèles | Consulter les versions et mettre en pause ou réactiver un moteur raccordé. La pause concerne les nouvelles analyses. Les archives historiques conservent leur provenance. |
| Calibration | Lire les rapports et lancer l’audit avec calibration contrôlée. Un lancement accepté ne signifie pas qu’un nouveau profil a été validé. |
| Utilisateurs | Consulter les comptes connus de TAKTIBOOM et leurs activités enregistrées ; approuver, suspendre ou bannir un compte non protégé, avec motif et révision. |
| Espaces publicitaires | Activer, désactiver ou remplacer les créations des neuf emplacements existants. Les modifications prennent effet au prochain chargement. |
| API | Consulter la configuration des fournisseurs, remplacer une clé en écriture seule, rétablir la configuration hébergée ou tester l’accès. |
| Opérations | Lancer la maintenance et suivre les travaux en cours, terminés ou échoués. |
| Journal | Consulter les actions administratives et leurs résultats, sans valeur secrète. |

## Calibration

Les moteurs et marchés sont évalués séparément. La politique 2.0.0 conserve les identités du moteur, de l’artefact, du sport, du marché et de la phase. Pour le profil Soccer éligible, elle requiert au moins 200 observations d’entraînement et 100 de validation chronologique, des résultats d’entraînement déjà connus avant les captures de validation et une amélioration validée. Un résultat de validation déjà consommé ne sert pas à sélectionner un nouveau candidat.

Les autres modèles disposent d’un audit de leurs contrats figés ; ce suivi ne signifie pas qu’ils disposent d’une promotion automatique de coefficients. Le portail expose les résultats et les limites du runtime. F1 reste signalé comme non raccordé lorsqu’aucun moteur prédictif exécuté n’est disponible.

## Fournisseurs et secrets

Les fournisseurs modifiables correspondent aux intégrations réellement utilisées par le runtime : Sportradar, OpenAI pour la transcription de coupons, et Open-Meteo pour la météo. Les sources publiques sans paramètre administrable ne sont pas présentées comme des comptes API configurables.

Les champs de clés sont vides à la lecture. Un champ vide préserve la clé existante ; le retrait explicite d’une surcharge rétablit la valeur hébergée lorsque celle-ci existe. Les valeurs saisies sont chiffrées dans le stockage serveur. Les tests sont de simples lectures bornées et ne génèrent pas de contenu IA. Un test antérieur à une modification est signalé comme ancien.

Variables de déploiement : `ROCKHAVEN_TAKTIBOOM_BRIDGE_KEY` sur les deux applications, `TB_CONTROL_ENCRYPTION_KEY` uniquement sur TAKTIBOOM. Les valeurs sont configurées via les paramètres privés d’hébergement, jamais dans Git. Changer la clé de chiffrement nécessite une migration du coffre existant ; ne pas la remplacer sans cette migration.

## Cohérence et suivi

Les écritures utilisent la révision reçue lors de la lecture. En cas de conflit, actualiser la rubrique avant de décider à nouveau. Le journal porte un identifiant d’acteur issu de la session serveur. Un indicateur visible signale immédiatement les commandes en cours ; le portail n’affiche leur résultat qu’après la réponse du serveur. Les travaux longs enregistrent leur état et sont consultables dans Opérations. Les identifiants des modèles, leurs versions et les versions du site restent des informations distinctes.
