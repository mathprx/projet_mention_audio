import numpy as np
import sounddevice as sd
import matplotlib.pyplot as plt
from scipy.signal import correlate

class Beamformer:
    def __init__(
        self,
        fs=44100,
        N_inputs=1,
        microphone_positions=None,
        sound_speed=343.0,
        microphone_spacing_cm=None,
    ):
        # test des paramètres d'entrée
        if not isinstance(N_inputs, (int, np.integer)) or N_inputs < 1:
            raise ValueError("N_inputs doit être un entier strictement positif")
        if not np.isfinite(fs) or fs <= 0:
            raise ValueError("La fréquence d'échantillonnage doit être positive")
        if not np.isfinite(sound_speed) or sound_speed <= 0:
            raise ValueError("La vitesse du son doit être positive")

        self.fs = fs
        self.N_inputs = N_inputs # Microphone array size
        self.sound_speed = sound_speed
        self.microphone_positions = None
        self.microphone_spacing_cm = None

        if microphone_positions is not None and microphone_spacing_cm is not None:
            raise ValueError(
                "Fournir soit les positions, soit l'espacement des microphones"
            )
        if microphone_spacing_cm is not None:
            if N_inputs < 2:
                raise ValueError("Un espacement nécessite au moins deux microphones")
            if not np.isfinite(microphone_spacing_cm) or microphone_spacing_cm <= 0:
                raise ValueError("L'espacement doit être positif et exprimé en centimètres")
            spacing_m = microphone_spacing_cm / 100.0
            x_positions = (
                np.arange(N_inputs, dtype=float) - (N_inputs - 1) / 2
            ) * spacing_m
            microphone_positions = np.column_stack(
                (x_positions, np.zeros(N_inputs))
            )
            self.microphone_spacing_cm = float(microphone_spacing_cm)

        if microphone_positions is not None: # positions fournies
            positions = np.asarray(microphone_positions, dtype=float)
            if (
                positions.ndim != 2
                or positions.shape[0] != N_inputs
                or positions.shape[1] not in (2, 3)
                or not np.all(np.isfinite(positions))
            ):
                raise ValueError(
                    "Les positions doivent avoir la forme "
                    "(N_inputs, 2) ou (N_inputs, 3), en mètres"
                )
            self.microphone_positions = positions

        self.input = None # Signal audio source
        self.output = None  # Signal de sortie après traitement
        self.recording = None  # Signaux bruts reçus par les microphones
        self.lag = None  # Décalage temporel (matériel)
        self.gain = None  # Gain appliqué au signal
        self.noise = None # bruit ambiant pour estimer le SNR
        self.snr = None
        
        # Direction de focalisation par rapport au centre de l'array
        self.az = None
        self.el = None

    def process(
        self,
        input_signal,
        margin=0.25,
        plot=False,
        azimuth=None,
        elevation=0.0,
        estimate_direction=True,
        scan_step_degrees=10.0,
    ):
        """Joue un signal mono, enregistre l'array et estime le SNR beamformé.

        ``azimuth`` et ``elevation`` sont en radians. Si aucun azimut n'est
        fourni, l'orientation est estimée par balayage lorsque l'array possède
        au moins deux microphones et une géométrie connue. ``scan_step_degrees``
        règle la résolution du balayage.
        """
        fs = self.fs
        x = np.asarray(input_signal, dtype=float)
        if x.ndim == 2:
            x = x.mean(axis=1)  # mono
        if x.ndim != 1 or not np.all(np.isfinite(x)):
            raise ValueError("Le signal doit être un tableau audio fini")
        if not np.isfinite(margin) or margin < 0:
            raise ValueError("La marge doit être positive ou nulle")
        m = int(margin * fs)
        if len(x) <= 2 * m:
            raise ValueError("Signal trop court pour la marge demandée")
        if not np.any(x):
            raise ValueError("Le signal d'entrée est silencieux")

        # Silence avant/après : le début du son n'est pas coupé et la fin absorbe la latence
        pad_before, pad_after = fs // 2, fs
        self.output = None
        self.lag = None
        self.gain = None
        self.noise = None
        self.snr = None
        self.recording = None
        self.az = None
        self.el = None
        self.input = np.concatenate([np.zeros(pad_before), x, np.zeros(pad_after)])
        out = sd.playrec(self.input, fs, channels=self.N_inputs)
        sd.wait()
        self.recording = np.asarray(out, dtype=float)
        if self.recording.ndim == 1 and self.N_inputs == 1:
            self.recording = self.recording[:, None]
        if (
            self.recording.ndim != 2
            or self.recording.shape[1] != self.N_inputs
            or not np.all(np.isfinite(self.recording))
        ):
            raise ValueError("L'enregistrement doit contenir un signal fini par microphone")

        if azimuth is None and estimate_direction and self.N_inputs > 1:
            if self.microphone_positions is None:
                raise ValueError(
                    "Les positions des microphones sont nécessaires pour "
                    "estimer la direction"
                )
            self.az, self.el = self.estimate_direction(
                self.recording, step_degrees=scan_step_degrees
            )
        else:
            self.az = azimuth
            self.el = elevation if azimuth is not None else None
        self.output = self.beamform(
            self.recording,
            azimuth=self.az,
            elevation=self.el if self.el is not None else 0.0,
        )

        self.calculate_SNR(start=pad_before + m, stop=pad_before + len(x) - m)

        if plot:
            plt.plot(self.output)
            plt.show()
        return self.snr

    def beamform(self, microphone_signals, azimuth=None, elevation=0.0):
        """Aligne et moyenne un tableau de signaux de forme (échantillons, micros).

        Les positions des microphones sont en mètres. L'azimut est mesuré depuis
        l'axe x dans le plan xy, et l'élévation depuis le plan xy, en radians.
        """

        signals = np.asarray(microphone_signals, dtype=float)
        if (
            signals.ndim != 2
            or signals.shape[1] != self.N_inputs
            or signals.shape[0] == 0
            or not np.all(np.isfinite(signals))
        ):
            raise ValueError(
                "Les signaux doivent avoir la forme (échantillons, N_inputs) "
                "et contenir des valeurs finies"
            )
        if azimuth is not None and not np.isfinite(azimuth):
            raise ValueError("L'azimut doit être fini")
        if not np.isfinite(elevation):
            raise ValueError("L'élévation doit être finie")

        aligned = signals

        if azimuth is not None:
            if self.microphone_positions is None:
                raise ValueError(
                    "Les positions des microphones sont nécessaires pour orienter le faisceau"
                )
            direction = np.array(
                [
                    np.cos(elevation) * np.cos(azimuth),
                    np.cos(elevation) * np.sin(azimuth),
                ]
            )
            if self.microphone_positions.shape[1] == 3:
                direction = np.append(direction, np.sin(elevation))
            centered_positions = self.microphone_positions - np.mean(
                self.microphone_positions, axis=0
            )
            arrival_delays = (
                -centered_positions @ direction / self.sound_speed * self.fs
            )
            sample_indices = np.arange(signals.shape[0])
            aligned = np.column_stack(
                [
                    np.interp(
                        sample_indices + delay,
                        sample_indices,
                        signals[:, channel],
                        left=0.0,
                        right=0.0,
                    )
                    for channel, delay in enumerate(arrival_delays)
                ]
            )

        return np.mean(aligned, axis=1)

    def estimate_direction(
        self,
        microphone_signals,
        azimuths=None,
        elevations=None,
        step_degrees=10.0,
    ):
        """Balaye une grille angulaire et retient la puissance beamformée maximale.

        Les grilles ``azimuths`` et ``elevations`` sont en radians. Par défaut,
        le balayage utilise un pas de ``step_degrees`` degrés. Pour une géométrie
        linéaire 2D, l'élévation est supposée nulle et l'azimut est un représentant
        parmi les deux directions symétriques possibles.
        """
        if self.N_inputs < 2 or self.microphone_positions is None:
            raise ValueError(
                "Au moins deux microphones et leurs positions sont nécessaires "
                "pour estimer la direction"
            )
        signals = np.asarray(microphone_signals, dtype=float)
        if (
            signals.ndim != 2
            or signals.shape[1] != self.N_inputs
            or signals.shape[0] == 0
            or not np.all(np.isfinite(signals))
        ):
            raise ValueError(
                "Les signaux doivent avoir la forme (échantillons, N_inputs) "
                "et contenir des valeurs finies"
            )
        if not np.isfinite(step_degrees) or not 0 < step_degrees <= 180:
            raise ValueError("Le pas de balayage doit être entre 0 et 180 degrés")

        centered_positions = self.microphone_positions - np.mean(
            self.microphone_positions, axis=0
        )
        if azimuths is None:
            if self.microphone_positions.shape[1] == 2 and np.linalg.matrix_rank(
                centered_positions
            ) == 1:
                axis = np.linalg.svd(centered_positions, full_matrices=False)[2][0]
                if axis[0] < 0 or (axis[0] == 0 and axis[1] < 0):
                    axis = -axis
                axis_azimuth = np.arctan2(axis[1], axis[0])
                azimuths = axis_azimuth + np.deg2rad(
                    np.arange(0.0, 180.0 + step_degrees / 2, step_degrees)
                )
            else:
                azimuths = np.deg2rad(np.arange(-180.0, 180.0, step_degrees))
        else:
            azimuths = np.asarray(azimuths, dtype=float)
        if elevations is None:
            if self.microphone_positions.shape[1] == 2 and np.linalg.matrix_rank(
                centered_positions
            ) == 1:
                elevations = np.array([0.0])
            else:
                elevation_min = (
                    0.0 if self.microphone_positions.shape[1] == 2 else -90.0
                )
                elevations = np.deg2rad(
                    np.arange(
                        elevation_min,
                        90.0 + step_degrees / 2,
                        step_degrees,
                    )
                )
        else:
            elevations = np.asarray(elevations, dtype=float)
        if (
            azimuths.ndim != 1
            or elevations.ndim != 1
            or azimuths.size == 0
            or elevations.size == 0
            or not np.all(np.isfinite(azimuths))
            or not np.all(np.isfinite(elevations))
        ):
            raise ValueError("Les grilles d'angles doivent être des tableaux finis non vides")

        edge = int(
            np.ceil(
                np.max(np.linalg.norm(centered_positions, axis=1))
                * self.fs
                / self.sound_speed
            )
        ) + 1
        if signals.shape[0] <= 2 * edge:
            raise ValueError("Enregistrement trop court pour balayer les directions")

        best_power = -np.inf
        best_azimuth = None
        best_elevation = None
        for candidate_elevation in elevations:
            for candidate_azimuth in azimuths:
                candidate = self.beamform(
                    signals,
                    azimuth=float(candidate_azimuth),
                    elevation=float(candidate_elevation),
                )
                power = np.var(candidate[edge:-edge])
                if power > best_power:
                    best_power = power
                    best_azimuth = float(candidate_azimuth)
                    best_elevation = float(candidate_elevation)

        self.az = best_azimuth
        self.el = best_elevation
        return self.az, self.el

    def calculate_SNR(self, start, stop):
        """Estime le SNR reçu à partir du silence initial et de la fenêtre utile.

        Le bruit de fond est supposé stable entre les deux fenêtres. La puissance
        utile inclut les éventuelles distorsions et le bruit présent dans la source.
        """
        self.lag = None
        self.gain = None
        self.noise = None
        self.snr = None
        if self.input is None or self.output is None:
            raise ValueError("Aucun enregistrement disponible")
        if start < 0 or stop > len(self.input) or stop <= start:
            raise ValueError("Fenêtre de signal invalide")

        c = correlate(self.output, self.input, mode="full")
        self.lag = int(np.argmax(np.abs(c)) - (len(self.input) - 1))

        if start + self.lag < 0 or stop + self.lag > len(self.output):
            raise ValueError(f"Fenêtre hors de l'enregistrement (lag={self.lag})")

        noise_start = int(0.1 * self.fs)
        noise_stop = int(0.4 * self.fs)
        if noise_stop <= noise_start or noise_stop > self.fs // 2 + self.lag:
            raise ValueError("La fenêtre de bruit ne précède pas le signal reçu")
        self.noise = self.output[noise_start:noise_stop]
        signal = self.output[start + self.lag:stop + self.lag]
        noise_power = np.var(self.noise)
        total_power = np.var(signal)
        if not np.isfinite(noise_power) or noise_power <= 0:
            raise ValueError("La puissance du bruit mesuré doit être finie et non nulle")
        if not np.isfinite(total_power) or total_power <= noise_power:
            raise ValueError("La puissance du signal reçu ne dépasse pas celle du bruit")

        self.snr = 10 * np.log10((total_power - noise_power) / noise_power)
        return self.snr
