import numpy as np
from collections.abc import Callable
import matplotlib.pyplot as plt

c=343  # Speed of sound in air in m/s
margin_factor = 10  # Factor to have margin on the characteristic times


def zero_signal(t):
    return 0

def energy(signal: Callable[[float], float], time_window:tuple[float,float], caracteristic_time:float):
    t = np.linspace(time_window[0], time_window[1], int(margin_factor*(time_window[1]-time_window[0])/caracteristic_time)) # the factor margin_factor is to have margin on the caracteristic time and is arbitrary
    return np.sum([signal(t_)**2 for t_ in t])

class Source:
    def __init__(self,
                    name: str,
                    coordinates:np.ndarray=np.array([0, 0]),
                    signal: Callable[[float], float]=zero_signal
                    ):
        self.name = name
        self.coordinates = coordinates
        self.signal = signal

class Receiver:
    def __init__(self,
                 name:str,
                 sources=[],
                 coordinates=np.array([0, 0])
                 ):
        self.name = name
        self.coordinates = coordinates
        self.sources = sources

    def receive_single_source(self, source):
        distance = np.linalg.norm(self.coordinates - source.coordinates)
        time_delay = distance / c 
        return lambda t: source.signal(t-time_delay)

    def receive_all_sources(self):
        received_signals = []
        for source in self.sources:
            received_signals.append(self.receive_single_source(source))
        return lambda t : sum( [s(t) for s in received_signals] )

class Array:
    def __init__(self,
                 name:str,
                 receivers:list[Receiver]=[],
                 ):
        self.name = name
        self.receivers = receivers
       
    def receive_single_source(self, source):
        return [receiver.receive_single_source(source) for receiver in self.receivers]

    def receive_all_sources(self):
        return [receiver.receive_all_sources() for receiver in self.receivers]

    def plot_all_sources(self, time_window:tuple[float,float], caracteristic_time):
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
                 receiver_number:int=3,
                 angle:float=0.0,
                 spacing:float=1.0
                 ):
        super().__init__(name=name)
        self.coordinates = coordinates
        self.angle = angle
        self.spacing = spacing
        self.receiver_number = receiver_number
        self.receivers = self.create_receivers()
        self.ghost_receiver = Receiver(name=self.name+"_ghost_receiver", coordinates=self.coordinates) # used to receive the signal from the target source as if it was a single receive, to compare with the beamformed signal for example

    def create_receivers(self):
        receivers = []
        N = self.receiver_number
        for i in range(N):
            receiver_position = self.coordinates + (i - (N-1)/2) * self.spacing * np.array([np.cos(self.angle + np.pi/2), np.sin(self.angle + np.pi/2)])
            receivers.append(Receiver(name=self.name+f"_receiver_{i+1}", coordinates=receiver_position))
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
        return signal

    def find_angle_of_arrival(self, time_window:tuple[float,float],caracteristic_time, angle_step:float=np.pi/180, angle_min=-np.pi/2, angle_max = np.pi/2):
        angles = np.arange(angle_min, angle_max, angle_step)
        max_energy = -np.inf
        best_angle = None
        for angle in angles:
            energy = energy(self.beamformed_listening_plane_wave(angle), time_window, caracteristic_time)
            if energy > max_energy:
                max_energy = energy
                best_angle = angle
        return best_angle

    # Plotting methods
    def plot_beamformed_signal(self, angle:float, time_window:tuple[float,float], caracteristic_time):
        beamformed_signal = self.beamformed_listening_plane_wave(angle)
        t = np.linspace(time_window[0], time_window[1], int(margin_factor*(time_window[1]-time_window[0])/caracteristic_time)) # the factor margin_factor is to have margin on the caracteristic time
        signal_values = [beamformed_signal(t_) for t_ in t]
        plt.plot(t, signal_values)
        plt.title(f"Beamformed Signal at Angle {angle} radians")
        plt.xlabel("Time (s)")
        plt.ylabel("Amplitude")
        plt.grid()
        plt.show()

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
        energies = [energy(self.beamformed_listening_plane_wave(angle), time_window, caracteristic_time) for angle in angles]
        plt.plot(angles, energies)
        plt.title("Energy of Beamformed Signal vs Angle")
        plt.xlabel("Angle (radians)")
        plt.ylabel("Energy")
        plt.grid()
        plt.show()
    


class Environment:
    def __init__(self,
                 sources:list[Source]=[],
                 receivers:list[Receiver]=[],
                 arrays:list[Array]=[],
                 everyone_ears_everywhere=False,
                 ):
        self.sources = sources
        self.receivers = receivers
        self.arrays = arrays
        if everyone_ears_everywhere:
            for receiver in self.receivers:
                receiver.sources = self.sources
            for array in self.arrays:
                for receiver in array.receivers:
                    receiver.sources = self.sources
                array.ghost_receiver.sources = self.sources

    def show_environment(self):
        plt.figure(figsize=(10, 10))
        for source in self.sources:
            plt.scatter(source.coordinates[0], source.coordinates[1], color='red', label=source.name)
            plt.text(source.coordinates[0], source.coordinates[1], source.name, fontsize=12, ha='right')
        for receiver in self.receivers:
            plt.scatter(receiver.coordinates[0], receiver.coordinates[1], color='blue', label=receiver.name)
            plt.text(receiver.coordinates[0], receiver.coordinates[1], receiver.name, fontsize=12, ha='right')
        for array in self.arrays:
            for receiver in array.receivers:
                plt.scatter(receiver.coordinates[0], receiver.coordinates[1], color='green', label=receiver.name)
            plt.text(array.coordinates[0], array.coordinates[1], array.name, fontsize=12, ha='right')
        plt.xlabel('X Coordinate')
        plt.ylabel('Y Coordinate')
        plt.title('Environment Layout')
        plt.grid()
        plt.axis('equal')
        plt.show()


    def add_source(self, source: Source):
        self.sources.append(source)

    def add_array(self, array: Array):
        self.arrays.append(array)


if __name__ == "__main__":
    # Define parameters for the simulation
    distance = 15
    T = 0.0001
    lamb = c*T
    
    # Define two sources at different angles
    theta_1 = np.pi/3
    source1 = Source(name="Source_1", 
                     coordinates=distance*np.array([np.cos(theta_1), np.sin(theta_1)]),
                     signal=lambda t: (0<t)*np.sin(2*np.pi*t/T))
    
    theta_2 = np.pi/6
    source2 = Source(name="Source_2", 
                     coordinates=distance*np.array([np.cos(theta_2), np.sin(theta_2)]),
                     signal=lambda t: (0<t)*np.sin(2*np.pi*t/T))

    target_source = source1
    target_angle = np.arctan2(target_source.coordinates[1], target_source.coordinates[0])
    print(target_angle)

    # Create an array
    spacing = lamb/2
    receiver_number = 30
    receiver1 = Receiver(name="Receiver_1", sources=[source1, source2], coordinates=np.array([0, 0]))
    array1 = Simple_array(name="Array_1", coordinates=np.array([0, 0]), receiver_number=receiver_number, angle=0, spacing=spacing)
    
    # Create an environment and add sources and arrays
    env = Environment(sources=[source1,source2], receivers=[receiver1], arrays=[array1], everyone_ears_everywhere=True)
    env.show_environment()

    # Calculate time window for plotting
    t_propagation = distance/c
    delta_t_max = (receiver_number-1)*spacing/c
    time_window = (t_propagation-2*delta_t_max, t_propagation+2*delta_t_max)
    t = np.linspace(t_propagation-delta_t_max, t_propagation+delta_t_max, 1000)

    #
    array1.plot_all_sources(time_window=(t_propagation-2*delta_t_max, t_propagation+2*delta_t_max), caracteristic_time=T)
    array1.plot_beamformed_and_target_signal(target_source=target_source, time_window=(t_propagation-2*delta_t_max, t_propagation+2*delta_t_max), caracteristic_time=T)
    array1.plot_energy_vs_angle(time_window=(t_propagation-2*delta_t_max, t_propagation+2*delta_t_max), caracteristic_time=T)

    