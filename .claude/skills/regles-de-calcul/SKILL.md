---
name: regles-de-calcul
description: Règles de calcul de Betwit (cote, points d'un pari de match, pari surprise, classement final, classements). À utiliser avant d'écrire, modifier, tester ou relire tout code qui calcule ou affiche des points, une cote ou un classement.
---

# Règles de calcul de Betwit

Référence : `docs/cahier-des-charges.md`, section 2. Si une règle change, mettre à jour les deux fichiers.

Le calcul vit dans un module sans accès à la base, couvert par des tests reprenant les cas ci-dessous.

## Conditions

- Un seul pari par joueur et par match, et par joueur et par compétition pour le classement final.
- Pari modifiable jusqu'au coup d'envoi (heure du serveur, stockée en UTC). Au coup d'envoi exact, il est fermé.
- Refuser un pari si `essais × 5 > score` pour une équipe, ou si une valeur est négative.
- Cote et paris des autres cachés avant le coup d'envoi.
- Points calculés seulement pour un match « terminé ». Le calcul est idempotent : une correction recalcule sans doublon.
- Match annulé : paris annulés, aucun point, aucun poids dans les classements.

## Cote

    cote = max(1, (N + 1 - n) / N × 7)   arrondie à 2 décimales

`N` = paris sur le match, tous joueurs. `n` = paris dont l'issue est l'issue réelle. L'issue d'un pari se déduit du score pronostiqué. Figée au coup d'envoi.

| N | n | cote |
|---|---|---|
| 10 | 6 | 3.5 |
| 10 | 3 | 5.6 |
| 10 | 1 | 7.0 |
| 10 | 10 | 1.0 (0,7 relevé au minimum) |
| 100 | 80 | 1.47 |
| 100 | 15 | 6.02 |
| 1 | 1 | 7.0 |

Aucun pari sur le match : ne pas diviser par zéro, aucune cote.

## Points d'un match

| Élément | Points |
|---|---|
| Bonne issue | 2 × cote |
| Écart signé exact, avec la bonne issue | +4 |
| Écart à 5 points près, avec la bonne issue (non cumulé avec +4) | +2 |
| Score exact | +2 par équipe, même si l'issue est fausse |
| Essais exacts | +1 par équipe, même si l'issue est fausse |

Écart = score domicile - score extérieur.

### Pari de bonus

Un choix par équipe : aucun (par défaut), offensif ou défensif. Jugé sur le résultat réel, sans lien avec le score pronostiqué. Raisons du barème : `docs/etude-bonus.md`.

| Pari | Condition | Obtenu | Non obtenu |
|---|---|---|---|
| Offensif | l'équipe marque au moins 4 essais | +2 | -2 |
| Défensif | l'équipe perd de 1 à 7 points | +4 | -1 |

Résultat 24-27, essais 4-3, domicile offensif et extérieur défensif : +2 - 1 = +1. Maximum +6, minimum -4.

### Pari surprise

Le joueur parie ou passe. Accepté et réalisé : + gain. Accepté et non réalisé : - perte. Passé : 0. Un match ne passe à « terminé » que si le résultat du pari surprise proposé est renseigné.

### Cas de test

Résultat 24-17, essais 3-2, cote 3.5, sans pari surprise ni bonus :

| Pari (score, essais) | Détail | Total |
|---|---|---|
| 24-17, 3-2 | 7 + 4 + 4 + 2 | 17 |
| 27-17, 3-2 | 7 + 2 + 2 + 2 | 13 |
| 30-18, 4-2 | 7 + 2 (écart 12, à 5 près) + 0 + 1 | 10 |
| 31-18, 4-2 | 7 + 0 (écart 13, à 6 près) + 0 + 1 | 8 |
| 40-10, 5-1 | 7 | 7 |
| 10-17, 1-2 | 0 + 0 + 2 + 1 | 3 |
| 17-24, 2-3 | rien | 0 |

Résultat 20-20, essais 2-2, cote 7 : pari 13-13, 1-1 donne 14 + 4 = 18.

Avec un pari surprise « gain 3, perte 2 » sur le premier cas : 20 s'il se réalise, 15 sinon, 17 si le joueur passe. Un total peut être négatif.

## Classement final (6 nations)

Fermé au coup d'envoi du premier match.

| Élément | Points |
|---|---|
| Équipe à la bonne place | 2 chacune |
| Bon vainqueur (cumulé avec sa place) | +2 |
| Classement complet exact | +15 |
| Grand chelem coché : l'équipe classée 1re par le joueur gagne ses 5 matchs | +3, sinon -3 |
| Case 6e cochée : l'équipe classée 6e par le joueur perd ses 5 matchs | +3, sinon -3 |

Case non cochée : 0. Maximum 35. Classement parfait sans case cochée : 29. Les 6 équipes doivent être différentes. Un match nul empêche le grand chelem comme la case 6e.

## Classements

- Joueurs, par compétition : points de match + points de classement final. Égalité : nombre de bonnes issues, puis d'écarts exacts.
- Équipes d'amis : même calcul, limité aux membres. La cote reste celle de tous les joueurs.
- Nations : victoire 4, nul 2, +1 à partir de 4 essais, +1 pour une défaite de 7 points ou moins, +3 pour le grand chelem. Départage à la différence de points. Ne compter que les matchs terminés de la compétition.
