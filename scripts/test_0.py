import numpy as np
from collections.abc import Callable
import matplotlib.pyplot as plt

c=343  # Speed of sound in air in m/s

def zero_signal(t):
    return 0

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
        time_delay = distance / c  # Assuming speed of sound in air is c in m/s
        return lambda t: source.signal(t-time_delay)

    def receive_all_sources(self):
        received_signals = []
        for source in self.sources:
            received_signals.append(self.receive_single_source(source))
        return lambda t : sum( [s(t) for s in received_signals] )

class Array:
    def __init__(self,
                 name:str,
                 receivers:list[Receiver]=[]
                 ):
        self.name = name
        self.receivers = receivers

    def receive_single_source(self, source):
        return [receiver.receive_single_source(source) for receiver in self.receivers]

    def receive_all_sources(self):
        return [receiver.receive_all_sources() for receiver in self.receivers]

class Simple_array(Array):
    def __init__(self,
                 name:str,
                 coordinates:np.ndarray=np.array([0, 0]),
                 receiver_number:int=3,
                 angle:float=0.0,
                 spacing:float=1.0
                 ):
        super().__init__(name)
        self.coordinates = coordinates
        self.angle = angle
        self.spacing = spacing
        self.receiver_number = receiver_number
        self.receivers = self.create_receivers()

    def create_receivers(self):
        receivers = []
        N = self.receiver_number
        for i in range(N):
            x = self.coordinates[0] + (i-(N-1)/2) * self.spacing * np.cos(self.angle)
            y = self.coordinates[1] + (i-(N-1)/2) * self.spacing * np.sin(self.angle)
            receivers.append(Receiver(name=self.name+f"_receiver_{i+1}", coordinates=np.array([x, y])))
        return receivers

    def beamformed_listening_plane_wave(self, angle:float):
        signals = self.receive_all_sources()
        taus = [np.linalg.norm(receiver.coordinates - self.coordinates) * np.sin(angle - self.angle) / c for receiver in self.receivers]
        signal = lambda t : 1/self.receiver_number * sum([s(t+tau) for (s,tau) in zip(signals, taus)])
        return signal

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
    distance = 3
    T = 0.0001
    lamb = c*T
    receiver_number = 15
    spacing = lamb/2
    t_propagation = distance/c
    delta_t_max = (receiver_number-1)*spacing/c
    t = np.linspace(t_propagation-delta_t_max, t_propagation+delta_t_max, 1000)
    theta_1 = np.pi/2
    theta_2 = np.pi/6
    source1 = Source(name="Source_1", 
                     coordinates=distance*np.array([np.cos(theta_1), np.sin(theta_1)]),
                     signal=lambda t: (0<t<T)*np.sin(2*np.pi*t/T))
    source2 = Source(name="Source_2", 
                     coordinates=distance*np.array([np.cos(theta_2), np.sin(theta_2)]),
                     signal=lambda t: (0<t<T)*np.sin(2*np.pi*t/T))
    receiver1 = Receiver(name="Receiver_1", sources=[source1, source2], coordinates=np.array([0, 0]))
    array1 = Simple_array(name="Array_1", coordinates=np.array([0, 0]), receiver_number=receiver_number, angle=0, spacing=spacing)
    env = Environment(sources=[source1,source2], receivers=[receiver1], arrays=[array1], everyone_ears_everywhere=True)
    env.show_environment()
    signals = array1.receive_all_sources()
    for i, signal in enumerate(signals):
        received_signal = [signal(t_) for t_ in t]
        plt.plot(t, received_signal, label=f"Receiver {i+1}")
    plt.title("Received Signals at Array Receivers")
    plt.xlabel("Time (s)") 
    plt.ylabel("Amplitude")
    plt.legend()
    plt.grid()
    plt.show()
    beamformed_signal = array1.beamformed_listening_plane_wave(angle=0)
    received_signal = [beamformed_signal(t_) for t_ in t]
    target_signal = [receiver1.receive_single_source(source1)(t_) for t_ in t]
    plt.plot(t, received_signal, label="Beamformed Signal")
    plt.plot(t, target_signal, label="Target Signal from Source 1", linestyle='dashed')
    plt.title("Beamformed Signal at Array")
    plt.xlabel("Time (s)")
    plt.ylabel("Amplitude")
    plt.legend()
    plt.grid()
    plt.show()

# if __name__ == "__main__":
#     # Example usage
#     source1 = Source(name="Source 1", coordinates=np.array([0, 0]), 
#                      signal=lambda t: 0<t<0.05)
#     source2 = Source(name="Source 2", coordinates=np.array([100, 0]), 
#                      signal=lambda t: 0<t<0.05)
    
#     receiver = Receiver(name="Receiver", sources=[source1, source2], coordinates=np.array([0, 50]))
    
#     # Get the combined received signal
#     combined_signal = receiver.receive_all_sources()

#     # Plot the received signal over time
#     t = np.linspace(0, 0.5, 1000)  
#     received_signal = [combined_signal(t_) for t_ in t]
#     plt.plot(t, received_signal)
#     plt.title("Received Signal at Receiver")
#     plt.xlabel("Time (s)")
#     plt.ylabel("Amplitude")
#     plt.grid()
#     plt.show()
    