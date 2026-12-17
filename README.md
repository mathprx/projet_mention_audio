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

`scripts.Beamforming.Beamformer.process(signal)` lit le signal et enregistre
`N_inputs` microphones. Les canaux sont combinés par beamforming à retards et
somme, puis la méthode renvoie une estimation du SNR en dB. `bf.recording`
contient les canaux bruts et `bf.output` le signal beamformé.

Par défaut, `process` balaie les directions par pas de 10 degrés et retient
celle qui maximise la puissance du signal beamformé. `bf.az` et `bf.el` donnent
les angles estimés en radians. Les positions réelles des microphones (en
mètres, coordonnées x,y ou x,y,z) sont requises :

```python
bf = Beamformer(
    fs=44100,
    N_inputs=2,
    microphone_spacing_cm=10,
)
snr = bf.process(signal)
print(bf.az, bf.el)
```

`microphone_spacing_cm` suppose des microphones régulièrement espacés sur un axe
horizontal. Les positions complètes peuvent toujours être passées avec
`microphone_positions` pour une géométrie différente.
Le pas peut être changé avec `scan_step_degrees`. Sans positions, l'estimation
automatique est impossible pour plusieurs microphones ; pour désactiver le
balayage et moyenner les canaux, utiliser
`process(signal, estimate_direction=False)`. `beamform(signals, azimuth=...)`
traite directement un tableau multicanal de forme `(échantillons, microphones)`.

Pour l'array linéaire horizontal, l'élévation est supposée nulle et l'azimut
retourné est un représentant : les deux côtés de l'array sont indiscernables.
Plus généralement, un array linéaire ne permet pas de retrouver simultanément
azimut et élévation de façon unique. Sans positions ni espacement, l'estimation
automatique est impossible. Le SNR compare la puissance reçue pendant le signal
à celle du bruit mesuré pendant le silence initial ; `bf.lag` contient le retard
estimé en échantillons et `bf.snr` le dernier résultat.

Cette estimation suppose un bruit de fond stable. Le bruit déjà présent dans le
fichier audio et les distorsions sont inclus dans la puissance reçue.
