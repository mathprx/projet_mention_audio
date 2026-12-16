# Beamforming acoustique pour l'écoute d'oiseaux

Projet de R&D de six mois consacré à la simulation et à l'évaluation de méthodes de beamforming pour l'écoute et la détection d'oiseaux.

## Structure du projet

Organisation cible du dépôt, à faire évoluer au fil du projet :

```text
projet_mention_audio/
├── data/
├── docs/
│   ├── bibliographie/       # Articles et références
├── experiments/
├── notebooks/               # Analyses exploratoires et visualisations
├── results/
│   ├── figures/             # Graphiques exportés
│   └── reports/             # Résultats et bilans d'expériences
├── src/
│   └── beamforming/
│       ├── simulation/      # Sources, propagation, environnement et réseaux
│       ├── algorithms/      # Méthodes de beamforming
│       ├── audio/           # Chargement et traitement des signaux audio
│       └── visualization/   # Affichage des réseaux et des résultats
├── scripts/                 # Points d'entrée pour lancer les traitements
├── README.md
```

Les enregistrements volumineux et les résultats reproductibles peuvent être exclus du contrôle de version ; conserver dans le dépôt les scripts, configurations et documentation nécessaires pour les recréer.

## Estimation du SNR

`scripts.Beamforming.Beamformer.process(signal)` lit le signal et enregistre un
microphone, puis renvoie une estimation du SNR en dB. Le SNR compare la puissance
reçue pendant le signal à celle du bruit mesuré pendant le silence initial, en
soustrayant la puissance du bruit de la puissance totale. `bf.lag` contient le
retard estimé en échantillons ; `bf.snr` contient le dernier résultat.

Cette estimation suppose un bruit de fond stable. Le bruit déjà présent dans le
fichier audio et les distorsions sont inclus dans la puissance reçue. Le script
ne réalise pas encore de beamforming ni de comparaison multicanale.
