# Betwit : étude de l'existant et questions de cadrage

Établi à partir du code de la branche `update`, par lecture seule (l'application n'a pas été exécutée).

## 1. Objectifs de l'application actuelle

- Faire parier un groupe de joueurs sur le rugby, pour le plaisir : des points, pas d'argent.
- Couvrir le tournoi des 6 nations, puis la coupe du monde.
- Désigner comme champion le joueur qui a le plus de points à l'issue d'une compétition.
- Animer la communauté : pronostics des autres, classement, statistiques, organisateurs.

## 2. Règles de fonctionnement

| Sujet | Règle annoncée (`templates/rules.html`) | Ce que fait le code |
|---|---|---|
| Inscription | Réservée aux participants | Inscription libre via `/api/auth/register/`, e-mail unique |
| Participation | Compétitions auxquelles on est inscrit | Aucune inscription par compétition |
| Pari sur un match | Interdit après le coup d'envoi | L'ancien site filtre les matchs proposés ; l'API ne contrôle rien |
| Un pari par match et par joueur | Implicite | Vérifié par l'ancien site à la création ; ni l'API ni la base ne l'imposent |
| Pari classement | Avant le début du tournoi | Les 6 places, grand chelem, cuillère de bois ; aucun contrôle de date à l'enregistrement |
| Cote | Connue au coup d'envoi | Recalculée à chaque pari et publique immédiatement |
| Pari surprise | Facultatif, gain ou perte définis par l'organisateur | Présent |
| Résultats | Comptage automatique | Saisie manuelle du résultat (admin), puis calcul automatique |
| Équipes de joueurs | Non prévu | Absent |

États d'un tournoi : `Enabled`, `Comming`, `Archived`.

Rôles : visiteur (calendrier, classements, cotes), joueur (paris, profil, fuseau horaire), organisateur (admin Django : équipes, matchs, résultats, pari surprise).

## 3. Règles de calcul

### 3.1 Cote (`bets/models.py`, `calcul_rating`)

    cote = max(1, (N + 1 - n) / N × 7)

`N` = nombre de paris sur le match, `n` = nombre de paris sur l'issue concernée (domicile, nul, extérieur). L'issue d'un pari est déduite du score pronostiqué. La cote est arrondie à 2 décimales.

### 3.2 Points d'un pari de match

| Événement | Si juste | Si faux |
|---|---|---|
| Bonne issue (victoire, nul, défaite) | 2 × cote | 0 |
| Score exact d'une équipe (par équipe) | +1 | 0 |
| Nombre d'essais exact (par équipe) | +1 | 0 |
| Score exact des deux équipes | +6 | 0 |
| Bon écart, si le score n'est pas exact (écart signé) | +2 | 0 |
| Carton (si coché) | +1 | -1 |
| Drop (si coché) | +1 | -1 |
| Bagarre (si cochée) | +2 | -2 |
| Bonus offensif ou défensif (par équipe, si choisi) | +1 | -1 |
| Pari surprise | + gain défini sur le match | - perte définie sur le match |

Exemple : 10 parieurs, dont 6 sur la France, 3 sur l'adversaire, 1 sur le nul. Cotes : 3,5 / 5,6 / 7. Résultat 24-17, essais 3-2, bonus défensif extérieur, un carton. Un joueur ayant parié 24-19, essais 3-2, bonus défensif extérieur et carton marque 7 + 1 + 2 + 1 + 1 = **12 points**.

### 3.3 Pari sur le classement final

Barème annoncé, **jamais calculé par le code** (`TournamentBet.points_won` n'est alimenté nulle part) :

| Compétition | Événement | Points |
|---|---|---|
| 6 nations | Bon classement d'une équipe | 2 |
| 6 nations | Bon vainqueur | +2 |
| 6 nations | Grand chelem | +3 / -3 |
| 6 nations | Cuillère de bois | +3 / -3 |
| 6 nations | Classement parfait | 15 |
| Coupe du monde | Bon classement après les poules | 2 |
| Coupe du monde | Poule parfaite | 15 |
| Coupe du monde | Équipe finaliste | 4 |
| Coupe du monde | Vainqueur | 10 |

Les paris propres à la coupe du monde n'existent pas dans le modèle (6 places fixes, 5 journées au maximum).

### 3.4 Classement des joueurs

Somme des points des paris de match, toutes compétitions confondues. L'ancienne page ajoute les points du dernier pari tournoi, l'API et l'accueil non.

### 3.5 Classement sportif des équipes

Victoire 4, nul 2, bonus offensif à partir de 4 essais, bonus défensif pour une défaite de 7 points ou moins, +3 pour 5 victoires. Départage à la différence de points.

## 4. Défauts à ne pas reproduire

1. L'API accepte un pari après le coup d'envoi, voire après le résultat.
2. L'API accepte plusieurs paris d'un joueur sur un même match, qui comptent tous dans la cote et le classement.
3. Pari surprise : répondre « Non » fait toujours perdre des points, même quand « Non » est juste.
4. Les points sont calculés à chaque enregistrement d'un match, même non joué (score 0-0 par défaut).
5. Les points des paris tournoi ne sont pas calculés.
6. Les statistiques d'une équipe comptent tous ses matchs depuis le début du tournoi, toutes compétitions confondues.
7. Les règles écrites disent « plus de 4 essais » pour le bonus offensif, le code « 4 ou plus ».
8. Les tests sont vides.

## 5. Écart avec la cible

| Besoin | Existant |
|---|---|
| Équipes de parieurs entre amis | À créer |
| 6 nations | Partiel |
| Coupe du monde | Largement à créer |
| Statistiques d'aide au pari | Classement du tournoi seulement, pas d'historique |
| Paris sur les matchs | Présent, à fiabiliser |
| Paris sur les classements finaux | Saisie présente, calcul absent |

## 6. Questions de cadrage

Les questions marquées ★ bloquent la suite. La proposition sert de réponse par défaut.

### Vision et contraintes

1. ★ Points uniquement, ou argent réel (mises, cagnottes) ? L'argent réel soumet le site à la réglementation des jeux d'argent et change tout le projet. *Proposition : points uniquement.*
2. ★ Quelle première échéance : 6 nations 2027 (début 2027, dans quelques semaines) ou coupe du monde 2027 (automne) ? *Proposition : version complète pour la coupe du monde, avec les 6 nations seulement si un périmètre très réduit suffit.*
3. ★ Quel public : un cercle d'amis, ou ouvert à tous ? Combien d'utilisateurs ?
4. Qui développe et maintient, avec combien de temps par semaine ? Quel budget mensuel (hébergement, données) ?
5. Langues : français seul ou français et anglais ?

### Équipes de parieurs

6. ★ Un joueur peut-il appartenir à plusieurs équipes ? *Proposition : oui.*
7. ★ Un pari est-il commun à toutes ses équipes, ou différent par équipe ? *Proposition : un seul pari, compté partout.*
8. Comment rejoint-on une équipe : code, lien d'invitation, validation par le créateur ?
9. Classement entre équipes en plus du classement interne ? Avec quelle règle (moyenne, total, meilleurs N) ?
10. Quand voit-on les paris des autres ? *Proposition : après le coup d'envoi.*
11. Faut-il de la discussion dans l'équipe (commentaires, chambrage) ?

### Paris et calculs

12. ★ La cote se calcule sur tous les joueurs ou par équipe ? Par équipe, elle est peu significative à 4 ou 5 joueurs. *Proposition : tous les joueurs.*
13. ★ Garde-t-on le barème actuel ? Le score, les essais, l'écart et 7 options s'ajoutent : faut-il simplifier ?
14. La cote reste-t-elle cachée jusqu'au coup d'envoi, comme dans les règles écrites ?
15. Jusqu'à quand peut-on modifier un pari ? *Proposition : jusqu'au coup d'envoi, contrôlé par le serveur.*
16. Que garde-t-on parmi carton, drop, bagarre et pari surprise ? La bagarre est difficile à constater objectivement.
17. Classements finaux : quels paris exactement pour la coupe du monde (poules, qualifiés, demi-finalistes, finalistes, vainqueur) ?
18. En phase finale, parie-t-on sur le score à 80 minutes ou après prolongation ?
19. Un oubli de pari vaut-il 0 ? Faut-il des rappels ?
20. Faut-il aussi le tournoi féminin, les U20 ou les tournées internationales ? *Proposition : non au départ.*

### Statistiques et données

21. ★ D'où viennent les résultats : saisie manuelle, API payante, autre source dont les conditions d'usage le permettent ?
22. Quelles statistiques aident vraiment à parier : forme récente, confrontations directes, domicile et extérieur, moyenne de points et d'essais, classement mondial, cartons ?
23. Quelle profondeur d'historique (5 ans, 10 ans, toutes les coupes du monde) ?
24. Statistiques sur les joueurs de rugby, ou seulement sur les équipes et les rencontres ?
25. Statistiques sur les parieurs (évolution, taux de réussite) ?

### Usage et technique

26. ★ Surtout sur téléphone ? Site web adaptatif, application installable (PWA) ou application native ?
27. Notifications : e-mail, push, aucune ?
28. Connexion : e-mail et mot de passe, Google, autre ?
29. ★ Repart-on de zéro aussi pour la technique ? *Proposition : conserver Django REST et Angular, réécrire le modèle de données et les règles avec des tests.*
30. Faut-il reprendre les données existantes (comptes, historique des paris) ?
31. Quel hébergement ?
32. Fuseaux horaires : des joueurs en Nouvelle-Calédonie et en Europe à la fois ?

## 7. Après les réponses

1. Rédiger le cahier des charges : règles du jeu, parcours, priorités.
2. Définir l'architecture et le modèle de données.
3. Choisir les agents et les skills. Pressentis : cadrage produit, architecture, API Django, interface Angular, revue et tests. Skills possibles : « règles de calcul des points » et « import des résultats ».

## 8. Décisions et propositions (23/12/2026)

### Décidé

- Points uniquement, site ouvert à tous.
- Première cible : 6 nations 2027 (5 février au 13 mars 2027), test grandeur nature ; coupe du monde ensuite.
- Un joueur peut rejoindre plusieurs équipes ; cote calculée sur tous les joueurs.
- Support : téléphone, en PWA.

### Propositions (barème simplifié retenu le 24/12/2026, voir cahier-des-charges.md)

**Barème de match** : bonne issue 2 × cote ; écart exact +4, ou écart à 5 points près +2 (si l'issue est bonne) ; score exact +2 par équipe ; essais exacts +1 par équipe ; pari surprise Oui / Non / pas de réponse. Suppression des paris carton, drop, bagarre et bonus.

**Barème de classement** : inchangé (6 nations).

**Données** : saisie manuelle dans l'admin, puis import automatique (Highlightly, offre gratuite de 100 requêtes par jour, contenu à vérifier).

**Technique** (validé le 24/12/2026) : Django REST, PostgreSQL, SvelteKit en PWA.

**Périmètre 6 nations** : comptes, équipes avec lien d'invitation, paris de match et de classement, calculs testés, classements, statistiques simples. Reportés : discussion, notifications push, historique long, coupe du monde.
