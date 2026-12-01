# Rockhaven One 0.35.2 — Contrôles TAKTIBOOM

Publication du 30 novembre 2026. Le portail rassemble les modèles, la calibration, les utilisateurs, les neuf emplacements publicitaires, les API, les opérations et le journal TAKTIBOOM.

## Accès

- Portail : https://rockhavenone.noventra.ca/admin?site=taktiboom&section=dashboard
- Accès aux commandes : compte propriétaire Rockhaven One.
- Publication native : version Sites 81.

## Archive du code publié

Le dépôt GitHub conserve une base historique différente du runtime Sites. Cette archive ajoute uniquement les fichiers de cette release sous `releases/sites/0.35.2/` et ne remplace aucun fichier à la racine.

`source.json` identifie exactement les commits et arbres Sites. `source.patch.gz` est un patch Git complet et déterministe, avec les deux logos existants de TAKTIBOOM. Il s’applique au commit Sites de base indiqué ; il ne s’applique pas à la racine historique de ce dépôt GitHub.

Dans un checkout propre du dépôt Sites contenant le commit de base :

```sh
git switch --detach 05406b90e393814a5a32222ff44d47844168633c
gzip -dc /chemin/vers/source.patch.gz | git apply --index --binary -
git write-tree
```

L’arbre attendu est `518c638be85ec2fdc90f4f6989dc4c484b094bf0`. Le rejeu a été vérifié dans un index temporaire isolé, sans modification de la source publiée. Les SHA-256 des fichiers et du patch se trouvent dans `source.json`.

## Fonctionnement

- Commandes du portail réservées au propriétaire, vérification serveur, même origine pour les écritures.
- Passerelle serveur vers la seule origine TAKTIBOOM autorisée ; aucun secret transmis au navigateur.
- Activation et pause des modèles raccordés ; versions et capacités distinctes.
- Calibration encadrée : entraînement 200, validation 100, groupes et preuves antérieures aux matchs conservés. Aucune promotion de coefficients par la seule publication du portail.
- Modération des comptes TAKTIBOOM connus, décisions avec révision et protection des administrateurs.
- Neuf emplacements publicitaires, créations personnalisées et catalogue.
- Clés fournisseurs chiffrées, saisie uniquement, tests par produit, retour explicite à la configuration hébergée.
- Rapports de maintenance, état des opérations et journal des décisions.

Voir `operator-guide.md` pour les commandes et limites. `publication.json` contient les identifiants renvoyés par la publication native. `verification.json` précise les contrôles exécutés. Aucune valeur secrète n’est incluse dans cette archive.

## Correctif de transport 0.35.1

Le runtime Workers refuse `redirect:error`. Le pont emploie désormais `redirect:manual` et refuse explicitement tout statut 3xx avant de lire son corps. La clé du pont ne suit jamais une nouvelle destination. Le défaut a été reproduit localement et son correctif vérifié.

## Retour visuel 0.35.2

Les commandes affichent immédiatement leur état en cours avec un indicateur accessible. Les descriptions de Sigma et du modèle de tennis sont présentées en français. La confirmation de maintenance renvoie à son propre rapport. Les preuves du parcours métier de 0.35.1 et la portée exacte des vérifications sont conservées dans `verification.json`.
