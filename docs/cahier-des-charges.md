# Betwit v2 : cahier des charges

Version du 24/12/2026. Contexte et existant : `etude-projet.md`.

## 1. Objectif

Site de pronostics rugby à points, sans argent, ouvert à tous, sur téléphone (PWA). On se regroupe entre amis pour comparer ses pronostics. Première compétition : 6 nations 2027 (5 février au 13 mars), puis la coupe du monde 2027.

## 2. Règles du jeu

### 2.1 Pari sur un match

On saisit : score et nombre d'essais de chaque équipe, un bonus éventuel par équipe (aucun, offensif ou défensif), et on choisit de parier ou de passer sur le pari surprise.

- Un seul pari par joueur et par match, commun à toutes ses équipes.
- Modifiable jusqu'au coup d'envoi, contrôlé par le serveur. Un report décidé après l'heure prévue ne rouvre pas les paris, déjà dévoilés.
- Saisie refusée si essais × 5 dépasse le score.
- Les paris des autres et la cote sont cachés avant le coup d'envoi.
- Pas de pari : 0 point.

### 2.2 Cote

    cote = max(1, (N + 1 - n) / N × 7), arrondie à 2 décimales

`N` = paris sur le match (tous les joueurs), `n` = paris sur la bonne issue. Elle est figée au coup d'envoi.

### 2.3 Barème d'un match

| Élément | Points |
|---|---|
| Bonne issue (victoire, nul, défaite) | 2 × cote |
| Écart exact, avec la bonne issue | +4 |
| Écart à 5 points près, avec la bonne issue (non cumulé avec +4) | +2 |
| Score exact | +2 par équipe |
| Nombre d'essais exact | +1 par équipe |
| Bonus offensif parié sur une équipe : elle marque au moins 4 essais / non | +2 / -2 |
| Bonus défensif parié sur une équipe : elle perd de 7 points ou moins / non | +4 / -1 |
| Pari surprise accepté : l'événement se produit / ne se produit pas | + gain / - perte du match |
| Pari surprise passé | 0 |

L'écart est signé (score domicile moins score extérieur).

Le pari de bonus est indépendant du score pronostiqué, qu'il peut contredire : il sert à se rattraper. Étude et choix du barème : `etude-bonus.md`.

Exemple : résultat 24-17 (3 essais à 2), cote 3,5. Pari 27-17 (3 à 2) : issue 7, écart à 3 points près 2, score extérieur 2, essais 2, soit **13 points**.

### 2.4 Pari sur le classement final (6 nations)

Ouvert jusqu'au coup d'envoi du premier match.

| Élément | Points |
|---|---|
| Équipe à la bonne place | 2 chacune |
| Bon vainqueur | +2 |
| Classement complet exact | +15 |
| « Mon équipe classée 1re fera le grand chelem » (si coché) | +3 / -3 |
| « Mon équipe classée 6e perdra tous ses matchs » (si coché) | +3 / -3 |

Maximum : 35 points.

### 2.5 Classements

- Joueurs : points de match + points de classement final, par compétition. À égalité : nombre de bonnes issues, puis d'écarts exacts.
- Équipes d'amis : même calcul, limité aux membres.
- Nations : victoire 4, nul 2, +1 à partir de 4 essais, +1 pour une défaite de 7 points ou moins, +3 pour le grand chelem. Départage à la différence de points.

### 2.6 Résultats

Les points ne sont calculés que pour un match marqué « terminé ». Corriger un résultat recalcule tout sans doublon. Un match annulé annule ses paris.

## 3. Fonctionnalités

### Pour le 6 nations

1. Compte : inscription avec vérification de l'e-mail, connexion, mot de passe oublié, suppression du compte.
2. Matchs : calendrier à l'heure du joueur, saisie et modification des paris.
3. Classement final : saisie avant le 5 février.
4. Classements : général, par équipe d'amis, nations. Évolution du rang depuis le dernier match, courbe des points, comparaison avec un joueur, points pari par pari, détail des points de chaque pari.
5. Équipes d'amis : création, lien d'invitation, demande acceptée ou refusée par le propriétaire, départ, retrait d'un membre.
   - Le propriétaire peut changer le lien, ce qui désactive l'ancien.
   - S'il part ou supprime son compte, l'équipe passe au plus ancien membre. Sans autre membre, elle est supprimée.
   - Un e-mail vérifié est nécessaire pour parier, créer une équipe ou en rejoindre une.
6. Statistiques : forme sur 5 matchs, confrontations directes, moyennes de points et d'essais.
7. Organisateur (admin Django) : matchs, résultats, pari surprise, modération. Il ne voit pas le contenu des paris avant le coup d'envoi, et ne peut ni les modifier ni les supprimer.

### Plus tard

Coupe du monde (poules et phase finale), import automatique des résultats, notifications, discussion, classement entre équipes.

## 4. Modèle de données

| Objet | Contenu principal |
|---|---|
| User | pseudo, e-mail, fuseau horaire |
| Circle (équipe d'amis) | nom, créateur, code d'invitation |
| Membership | user, circle, date |
| JoinRequest | user, circle, date. Demande en attente |
| Competition | nom, année, état (le début est le premier coup d'envoi) |
| Nation | nom, drapeau |
| Match | compétition, phase, date UTC, nations, scores, essais, état, pari surprise (texte, gain, perte, réalisé ou non) |
| MatchBet | user, match, scores, essais, bonus par équipe, pari surprise accepté, points. Unique par (user, match) |
| RankingBet | user, compétition, grand chelem du 1er, 6e sans victoire, points. Unique par (user, compétition) |
| RankingBetLine | pari, nation, place. Nombre de places libre |

Le calcul des points est isolé dans un module sans accès à la base, couvert par des tests.

## 5. Technique

- API : Django REST, PostgreSQL.
- Interface : SvelteKit, PWA, conçue d'abord pour le téléphone.
- Comptes inactifs : après 2 ans sans connexion, e-mail d'avertissement, puis suppression 30 jours plus tard.
- Sécurité : contrôles des règles côté serveur, limitation des tentatives de connexion et d'inscription.

## 6. Jalons visés

| Date | Contenu |
|---|---|
| 10 janvier | Modèle, calculs testés, comptes, paris |
| 20 janvier | Classements, équipes d'amis, mise en ligne de test |
| 31 janvier | Ouverture aux joueurs, statistiques si le temps le permet |
| 5 février | Premier match |

## 7. Agents et skills

- Agents existants : `django-rest-api-developer` (API), `frontend-api-developer` (SvelteKit).
- Skill à créer : « règles de calcul », reprenant la section 2 et ses cas de test.
- Revue : `/code-review` et `/security-review` avant l'ouverture.

## 8. Points à confirmer

1. Hébergement : Docker Compose (`v2/compose.yaml`). Serveur, domaine et service d'e-mails à choisir avant le 20 janvier. Kubernetes, sans doute avec Helm, viendra bien plus tard.
