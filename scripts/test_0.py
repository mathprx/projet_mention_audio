import numpy as np
from collections.abc import Callable
import matplotlib.pyplot as plt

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

    def receive_single(self, source):
        distance = np.linalg.norm(self.coordinates - source.coordinates)
        time_delay = distance / 343  # Assuming speed of sound in air is 343 m/s
        return lambda t: source.signal(t-time_delay)

    def receive_all(self):
        received_signals = []
        for source in self.sources:
            received_signals.append(self.receive_single(source))
        return lambda t : sum( [s(t) for s in received_signals] )

class Array:
    def __init__(self,
                 name:str,
                 receivers:list[Receiver]=[]
                 ):
        self.name = name
        self.receivers = receivers

    def receive_all(self):
        return [receiver.receive_all() for receiver in self.receivers]

class Simple_array(Array):
    def __init__(self,
                 name:str,
                 coordinates:np.ndarray=np.array([0, 0]),
                 receiver_number:int=4,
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

    def beamformed_listening(self, angle:float):

        signal = 
        return signal

class Environment:
    def __init__(self,
                 sources:list[Source]=[],
                 receivers:list[Receiver]=[],
                 arrays:list[Array]=[]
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
                plt.text(receiver.coordinates[0], receiver.coordinates[1], receiver.name, fontsize=12, ha='right')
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
    source1 = Source(name="Source_1", coordinates=np.array([0, 100]))
    receiver1 = Receiver(name="Receiver_1", coordinates=np.array([50, 50]), sources=[source1])
    array1 = Simple_array(name="Array_1", coordinates=np.array([0, 0]), receiver_number=4, angle=np.pi/4, spacing=10)
    env = Environment(sources=[source1], receivers=[receiver1], arrays=[array1])
    env.show_environment()

# if __name__ == "__main__":
#     # Example usage
#     source1 = Source(name="Source 1", coordinates=np.array([0, 0]), 
#                      signal=lambda t: 0<t<0.05)
#     source2 = Source(name="Source 2", coordinates=np.array([100, 0]), 
#                      signal=lambda t: 0<t<0.05)
    
#     receiver = Receiver(name="Receiver", sources=[source1, source2], coordinates=np.array([0, 50]))
    
#     # Get the combined received signal
#     combined_signal = receiver.receive_all()

#     # Plot the received signal over time
#     t = np.linspace(0, 0.5, 1000)  
#     received_signal = [combined_signal(t_) for t_ in t]
#     plt.plot(t, received_signal)
#     plt.title("Received Signal at Receiver")
#     plt.xlabel("Time (s)")
#     plt.ylabel("Amplitude")
#     plt.grid()
#     plt.show()
    