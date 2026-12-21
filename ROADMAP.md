# Feuille de route

La suite de l'intégration, version par version. Il n'y a pas de date :
une version sort quand elle est fiable. L'ordre compte.

Règle qui vaut pour tout ce qui suit : une commande envoyée au traceur
n'est proposée qu'après un essai sur un vrai traceur, décrit dans la
section « Commandes envoyées au traceur » du README.

## 0.20 : commandes plus claires, arrivée depuis `georide`

- [ ] Message clair quand GeoRide refuse une commande parce qu'il y en a
  eu trop d'envoyées au traceur (aujourd'hui, une simple « HTTP 503 »).
- [ ] État réel d'une commande en attente, relu chez GeoRide, plutôt que
  l'heure prévue : une commande dont l'heure passe sans connexion du
  traceur peut être abandonnée.
- [ ] Mode éco : garder la dernière position connue sur la carte, car
  GeoRide n'envoie plus de position dans ce mode.
- [ ] Retour au mode normal observé sur un vrai traceur (seul l'envoi de
  la commande est confirmé aujourd'hui).
- [ ] README : passer de l'intégration `georide` à celle-ci.

## 0.21 : accessoires GeoRide

Chaque accessoire est d'abord ajouté en lecture, puis ses commandes une
fois essayées sur un vrai accessoire. Si tu as un accessoire et veux
aider, ouvre une issue avec les diagnostics.

- [ ] **Live Alarm** (sirène) : ses réglages en lecture (durée,
  déclenchement sur vibration ou ouverture), puis un bouton pour la
  faire sonner, remis seulement après un vrai déclenchement, moto
  réveillée et en lieu sûr.
- [ ] **Live Detect** : chaque détecteur appairé comme appareil rattaché
  à sa moto, avec ce que GeoRide en donne.
- [ ] **Live Wheel** : pression et température des pneus avant et
  arrière, avec les seuils d'alerte réglés dans l'appli.

## 0.22 : réglages restants

- [ ] Mode veille en interrupteur (aujourd'hui en lecture seule), une
  fois son application observée sur un vrai traceur.
- [ ] Sensibilité aux vibrations réglable depuis Home Assistant.
- [ ] Mode maintenance activable depuis Home Assistant.

## Idées, pas encore prévues

- Statistiques de trajets par mois.
- Lien de suivi en direct créé depuis Home Assistant (visible par
  d'autres : à faire avec prudence).
- Verrou manuel des GeoRide 1 et Mini : pas de traceur pour l'essayer ;
  il revient si un propriétaire peut le tester.

## Volontairement hors de l'intégration

Extinction du traceur, déclaration de vol, mise à jour du firmware,
abonnement : ils restent dans l'appli GeoRide.
