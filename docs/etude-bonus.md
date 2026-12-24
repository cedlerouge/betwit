# Étude : parier sur les bonus

Version du 24/12/2026. Barème validé le 24/12/2026. Règles générales : `cahier-des-charges.md`.

## 1. Objectif

Permettre à un joueur qui se trompe sur le score de se rattraper sur les bonus du rugby :

- **offensif** : une équipe marque au moins 4 essais ;
- **défensif** : une équipe perd de 7 points ou moins.

## 2. Options comparées

| | A. Bonus déduit du pronostic | B. Bonus choisi à part |
|---|---|---|
| Saisie | Rien de plus | Un choix par équipe |
| Points | +1 par bonus prévu et obtenu | Gain ou perte selon le bonus |
| Rattrapage si le vainqueur est faux | Faible : +1 par bonus offensif trouvé, rarement le défensif | Oui, le pari est indépendant du score |
| Risque pour le joueur | Aucun | Peut creuser son retard |

**Retenu : B.** Un bonus peut contredire le score pronostiqué : c'est voulu, c'est ce qui permet de se rattraper. B remplace A, car cumuler les deux compterait deux fois le même bonus.

## 3. Fréquence des bonus dans le 6 nations

| | 2017-2026 (150 matchs) | 2023-2026 (60 matchs) |
|---|---|---|
| Une équipe donnée obtient l'offensif | 30 % (91 sur 300) | 40 % (48 sur 120) |
| Une équipe donnée obtient le défensif | 19 % (56 sur 300) | 18 % (22 sur 120) |
| Le match donne un bonus défensif | 37 % | 37 % |
| Le vainqueur obtient l'offensif | 55 % | 68 % |
| Le perdant obtient l'offensif | 5 % | 12 % |

Le défensif est environ deux fois plus rare : il faut perdre, de peu, et une seule équipe peut l'obtenir.

## 4. Barèmes comparés

Bilan de 100 paris faits au hasard, avec les fréquences de 2023-2026 :

| Barème (réussi / raté) | Offensif | Défensif |
|---|---|---|
| +2 / -2 | **-40** | -127 |
| +4 / -1 | +100 | **-8** |
| +3 / -1 | +60 | -27 |

Un bon barème fait perdre un peu à celui qui joue au hasard et gagner à celui qui réfléchit.

- Un barème identique à +2 / -2 rend le défensif presque toujours perdant : personne ne le jouerait.
- Un barème identique à +3 / -1 rend l'offensif gagnant même au hasard : tout le monde le cocherait.

## 5. Règle retenue

Pour chaque équipe, le joueur choisit **aucun** (par défaut), **offensif** ou **défensif**.

| Pari | Réussi | Raté | Rentable au-delà de |
|---|---|---|---|
| Offensif | +2 | -2 | 1 fois sur 2 |
| Défensif | +4 | -1 | 1 fois sur 5 |
| Aucun | 0 | 0 | |

- Le bonus est jugé sur le résultat réel, quel que soit le score pronostiqué.
- Maximum par match : +6 (un offensif et un défensif). Minimum : -4 (deux offensifs ratés).
- Mêmes conditions que le reste du pari : modifiable jusqu'au coup d'envoi, caché aux autres avant, sans effet si le match est annulé.

**Exemple.** Pari : Irlande gagnante, « Irlande offensif » et « Angleterre défensif ». Résultat : l'Angleterre gagne 27-24, l'Irlande marque 4 essais. L'issue est perdue, l'offensif rapporte +2 et le défensif coûte 1, soit **+1**.

## 6. Limites

- 60 matchs récents donnent un ordre de grandeur, pas une valeur exacte. L'offensif est plus fréquent depuis 2023 que sur dix ans.
- Ces chiffres sont ceux d'une équipe prise au hasard. Un favori a plus de chances d'avoir l'offensif, un outsider le défensif.
- Le barème est à revoir après le 6 nations 2027, avec les paris réels, et avant la coupe du monde, où les écarts de niveau sont plus grands. Ne pas le changer en cours de tournoi.

Source : `v2/api/competitions/data/six_nations.csv`.
