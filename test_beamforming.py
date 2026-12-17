import unittest
from unittest.mock import patch

import numpy as np

from scripts.Beamforming import Beamformer


class BeamformerSNRTests(unittest.TestCase):
    def test_process_estimates_snr_from_recorded_silence(self):
        fs = 1000
        delay = 40
        rng = np.random.default_rng(42)
        source = rng.normal(0, 0.1, 2 * fs)

        def record(playback, samplerate, channels):
            self.assertEqual((samplerate, channels), (fs, 1))
            delayed = np.concatenate((np.zeros(delay), playback[:-delay]))
            reflected = np.concatenate((np.zeros(3), delayed[:-3]))
            recording = 0.3 * delayed + 0.2 * reflected
            recording += rng.normal(0, 0.005, len(playback))
            return recording[:, None]

        bf = Beamformer(fs=fs)
        with patch("scripts.Beamforming.sd.playrec", side_effect=record), \
             patch("scripts.Beamforming.sd.wait"):
            result = bf.process(source)

        self.assertEqual(bf.lag, delay)
        noise_power = np.var(bf.output[100:400])
        signal_power = np.var(bf.output[750 + delay:2250 + delay])
        expected = 10 * np.log10((signal_power - noise_power) / noise_power)
        self.assertAlmostEqual(result, expected)
        self.assertEqual(result, bf.snr)
        self.assertGreater(result, 15)

    def test_process_records_and_combines_all_microphones(self):
        fs = 1000
        rng = np.random.default_rng(7)
        source = rng.normal(0, 0.1, 2 * fs)

        def record(playback, samplerate, channels):
            self.assertEqual((samplerate, channels), (fs, 2))
            delayed = np.concatenate((np.zeros(20), playback[:-20]))
            recording = np.column_stack(
                (
                    0.5 * delayed + rng.normal(0, 0.002, len(playback)),
                    0.3 * delayed + rng.normal(0, 0.002, len(playback)),
                )
            )
            return recording

        bf = Beamformer(fs=fs, N_inputs=2)
        with patch("scripts.Beamforming.sd.playrec", side_effect=record), \
             patch("scripts.Beamforming.sd.wait"):
            bf.process(source, estimate_direction=False)

        self.assertEqual(bf.recording.shape, (len(bf.input), 2))
        np.testing.assert_allclose(bf.output, bf.recording.mean(axis=1))

    def test_beamform_steers_and_aligns_microphone_signals(self):
        fs = 343
        source = np.random.default_rng(42).normal(size=100)
        positions = np.array([[-1.0, 0.0], [1.0, 0.0]])
        centered_positions = positions - positions.mean(axis=0)
        delays = -centered_positions[:, 0] / 343 * fs
        indices = np.arange(len(source))
        signals = np.column_stack(
            [
                np.interp(
                    indices - delay, indices, source, left=0.0, right=0.0
                )
                for delay in delays
            ]
        )

        bf = Beamformer(
            fs=fs, N_inputs=2, microphone_positions=positions
        )
        output = bf.beamform(signals, azimuth=0.0)

        np.testing.assert_allclose(output[2:-2], source[2:-2])
        azimuth, elevation = bf.estimate_direction(
            signals,
            azimuths=np.deg2rad([0.0, 180.0]),
            elevations=np.deg2rad([0.0]),
        )
        self.assertEqual(azimuth, 0.0)
        self.assertEqual(elevation, 0.0)

    def test_linear_array_can_be_configured_with_spacing_in_centimeters(self):
        bf = Beamformer(fs=1000, N_inputs=2, microphone_spacing_cm=10)
        np.testing.assert_allclose(
            bf.microphone_positions,
            np.array([[-0.05, 0.0], [0.05, 0.0]]),
        )

        signal = np.random.default_rng(42).normal(size=1000)
        signals = np.column_stack((signal, signal))
        azimuth, elevation = bf.estimate_direction(signals, step_degrees=90)

        self.assertAlmostEqual(azimuth, np.pi / 2)
        self.assertEqual(elevation, 0.0)

    def test_process_estimates_direction_when_geometry_is_available(self):
        fs = 1000
        rng = np.random.default_rng(12)
        source = rng.normal(0, 0.1, 2 * fs)
        positions = np.array([[-0.1, 0.0], [0.1, 0.0]])
        bf = Beamformer(
            fs=fs, N_inputs=2, microphone_positions=positions
        )

        def record(playback, samplerate, channels):
            delayed = np.concatenate((np.zeros(20), playback[:-20]))
            return np.column_stack(
                (delayed, delayed + rng.normal(0, 0.001, len(playback)))
            )

        with patch("scripts.Beamforming.sd.playrec", side_effect=record), \
             patch("scripts.Beamforming.sd.wait"):
            bf.process(source, scan_step_degrees=90)

        self.assertIsNotNone(bf.az)
        self.assertIsNotNone(bf.el)

    def test_zero_noise_power_is_reported(self):
        bf = Beamformer(fs=1000)
        bf.input = np.concatenate((np.zeros(500), np.ones(1000), np.zeros(1000)))
        bf.output = bf.input.copy()
        with self.assertRaisesRegex(ValueError, "puissance du bruit"):
            bf.calculate_SNR(750, 1250)
        self.assertIsNone(bf.snr)

    def test_signal_no_stronger_than_noise_is_reported(self):
        bf = Beamformer(fs=1000)
        bf.input = np.concatenate((np.zeros(500), np.ones(1000), np.zeros(1000)))
        bf.output = np.tile([1.0, -1.0], 1250)
        correlation = np.zeros(2 * len(bf.input) - 1)
        correlation[len(bf.input) - 1] = 1
        with patch("scripts.Beamforming.correlate", return_value=correlation):
            with self.assertRaisesRegex(ValueError, "ne dépasse pas"):
                bf.calculate_SNR(750, 1250)
        self.assertIsNone(bf.snr)


if __name__ == "__main__":
    unittest.main()
