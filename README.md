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
