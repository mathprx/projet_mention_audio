import numpy as np
import matplotlib.pyplot as plt
from signals import Signal
from acoustic_basics import Source, Receiver

margin_factor = 10  # Factor to have margin on the characteristic times
c=343  # Speed of sound in air in m/s

class Array:
    def __init__(self,
                 name:str,
                 receivers:list[Receiver]=[],
                 sources:list[Source]=[],
                 ):
        self.name = name
        self.receivers = receivers
        self.set_source(sources)
        
    def set_source(self, sources):
        self.sources = sources
        for receiver in self.receivers :
            receiver.sources = self.sources
    
    def receive_single_source(self, source):
        return [receiver.receive_single_source(source) for receiver in self.receivers]

    def receive_all_sources(self):
        return [receiver.receive_all_sources() for receiver in self.receivers]

    def plot_each_signal(self, time_window:tuple[float,float], caracteristic_time):
        t = np.linspace(time_window[0], time_window[1], int(margin_factor*(time_window[1]-time_window[0])/caracteristic_time)) # the factor margin_factor is to have margin on the caracteristic time and is arbitrary
        for i, receiver in enumerate(self.receivers):
            signal = receiver.receive_all_sources()
            signal_values = [signal(t_) for t_ in t]
            plt.plot(t, signal_values, label=f"Receiver {i+1}")
        plt.title("Received Signals at Array Receivers")
        plt.xlabel("Time (s)")
        plt.ylabel("Amplitude")
        plt.legend()
        plt.grid()
        plt.show()

class Simple_array(Array):
    def __init__(self,
                 name:str,
                 coordinates:np.ndarray=np.array([0, 0]),
                 sources:list[Source]=[],
                 receiver_number:int=3,
                 angle:float=0.0,
                 spacing:float=1.0
                 ): 
        self.ghost_receiver = Receiver(name=name+"_ghost_receiver", coordinates=coordinates) # used to receive the signal from the target source as if it was a single receive, to compare with the beamformed signal for example
        super().__init__(name=name, sources=sources)
        self.coordinates = coordinates
        self.angle = angle
        self.spacing = spacing
        self.receiver_number = receiver_number
        self.receivers = self.create_receivers()

    def set_source(self, sources):
        super().set_source(sources=sources)
        self.ghost_receiver.sources = self.sources

    def create_receivers(self):
        receivers = []
        N = self.receiver_number
        for i in range(N):
            receiver_position = self.coordinates + (i - (N-1)/2) * self.spacing * np.array([np.cos(self.angle + np.pi/2), np.sin(self.angle + np.pi/2)])
            receivers.append(Receiver(name=self.name+f"_receiver_{i+1}", coordinates=receiver_position, sources=self.sources))
        return receivers


    # Methods to receive signals as if the array was a single receiver
    def receive_single_source_as_if_single_receiver(self, source):
        return self.ghost_receiver.receive_single_source(source)

    def receive_all_sources_as_if_single_receiver(self):
        return self.ghost_receiver.receive_all_sources()

    # Beamforming methods
    def beamformed_listening_plane_wave(self, angle:float):
        signals = self.receive_all_sources()
        N = self.receiver_number
        taus = [-(i-(N-1)/2)*self.spacing*np.sin(angle)/c for i in range(N)]
        signal = lambda t :  sum([s(t+tau) for (s,tau) in zip(signals, taus)])/self.receiver_number
        return Signal(signal)

    def find_angle_of_arrival(self, time_window:tuple[float,float],caracteristic_time, angle_step:float=np.pi/180, angle_min=-np.pi/2, angle_max = np.pi/2):
        angles = np.arange(angle_min, angle_max, angle_step)
        max_energy = -np.inf
        best_angle = None
        for angle in angles:
            energy = self.beamformed_listening_plane_wave(angle).energy(time_window, caracteristic_time)
            if energy > max_energy:
                max_energy = energy
                best_angle = angle
        return best_angle

    # Plotting methods

    def plot_beamformed_and_target_signal(self, target_source:Source, time_window:tuple[float,float], caracteristic_time):
        target_angle = np.arctan2(target_source.coordinates[1]-self.coordinates[1], target_source.coordinates[0]-self.coordinates[0])
        beamformed_signal = self.beamformed_listening_plane_wave(target_angle - self.angle)
        t = np.linspace(time_window[0], time_window[1], int(margin_factor*(time_window[1]-time_window[0])/caracteristic_time)) # the factor margin_factor is to have margin on the caracteristic time
        received_signal = [beamformed_signal(t_) for t_ in t]
        target_signal = [self.receive_single_source_as_if_single_receiver(target_source)(t_) for t_ in t]
        plt.plot(t, received_signal, label="Beamformed Signal")
        plt.plot(t, target_signal, label="Target Signal from " + target_source.name, linestyle='dashed')
        plt.title("Beamformed Signal vs Target Signal")
        plt.xlabel("Time (s)")
        plt.ylabel("Amplitude")
        plt.legend()
        plt.grid()
        plt.show()

    def plot_energy_vs_angle(self, time_window:tuple[float,float],caracteristic_time, angle_step:float=np.pi/180, angle_min=-np.pi/2, angle_max = np.pi/2):
        angles = np.arange(angle_min, angle_max, angle_step)
        energies = [self.beamformed_listening_plane_wave(angle).energy(time_window, caracteristic_time) for angle in angles]
        plt.plot(angles, energies)
        plt.title("Energy of Beamformed Signal vs Angle")
        plt.xlabel("Angle (radians)")
        plt.ylabel("Energy")
        plt.grid()
        plt.show()