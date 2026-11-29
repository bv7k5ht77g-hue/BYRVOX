# Rockhaven One 0.33.0 — sauvegarde du changement

Cette archive conserve exactement le changement validé dans Sites, avec le code, les tests, la documentation et les images binaires. Elle n'applique pas ce changement à l'ancienne base de code GitHub.

## Références

- Commit source Sites : `029e6b942df173fac0eed44e49b1eb3116984e96`.
- Base source Sites requise (version 0.32.0) : `abab9b9983d6e5e2d0f4da74b5d78712d3605298`.
- Arbre source obtenu (version 0.33.0) : `de621ce45846935f37c91386a4480b64a4e7714f`.
- Version Sites enregistrée : **77**.
- Parent GitHub conservé : `dd7813a82692f3754a1ac739c0378f070e2d0374`.

## Pourquoi une archive

La source de l'application sur GitHub est encore en version 0.12.0. La base Sites 0.32.0 n'existe pas dans son historique : 43 fichiers modifiés par ce changement y sont absents et 9 autres fichiers existants diffèrent. Appliquer seulement ces fichiers rendrait la branche incomplète; une copie globale pourrait remplacer des changements indépendants.

Tous les fichiers existants de la branche GitHub sont donc conservés. Ce dossier ajoute uniquement le patch exact, son manifeste et ces instructions. Cette branche est une **sauvegarde du changement**, pas une version intégrée prête à déployer. Les fichiers `.openai` ne sont pas modifiés.

## Intégrité et récupération

Le patch `rockhaven-one-0.33.0.patch` contient les 72 fichiers modifiés, y compris les logos et favicons binaires. Son SHA-256 est :

`ba2212ab34d229f061d81d5f01a5083509760ef5abe0911a5261bda13677c891`

Dans une copie propre de la source Sites correspondant exactement au commit de base, appliquer le patch avec `git apply --index --binary`. L'application a été vérifiée dans un index Git isolé : l'arbre résultant correspond exactement à `de621ce45846935f37c91386a4480b64a4e7714f`.

Une synchronisation distincte de la base Sites complète sera nécessaire avant de constituer une branche GitHub exécutable de la version 0.33.0. Cette sauvegarde ne modifie pas `main`, n'ouvre pas de pull request et ne déploie pas le site.

Au moment de la sauvegarde, la version Sites 77 reste enregistrée sans déploiement, en attente de la vérification DNS du domaine Rockhaven One.
