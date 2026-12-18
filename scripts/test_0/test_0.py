import numpy as np
import matplotlib.pyplot as plt
from signals import Signal
from acoustic_basics import Source, Receiver
from arrays import Array, Simple_array

margin_factor = 10  # Factor to have margin on the characteristic times
c=343  # Speed of sound in air in m/s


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

    def add_receiver(self, receiver: Receiver):
        self.receivers.append(receiver)

    def add_array(self, array: Array):
        self.arrays.append(array)


if __name__ == "__main__":
    # Define parameters for the simulation
    distance = 15
    T = 0.0001
    lamb = c*T
    
    # Define two sources at different angles
    theta_1 = 0
    source1 = Source(name="Source_1", 
                     coordinates=distance*np.array([np.cos(theta_1), np.sin(theta_1)]),
                     signal=Signal(lambda t: (0<t<T)*np.sin(2*np.pi*t/T))
                     )
    
    theta_2 = np.pi/6
    source2 = Source(name="Source_2", 
                     coordinates=distance*np.array([np.cos(theta_2), np.sin(theta_2)]),
                     signal=Signal(lambda t: (0<t<T)*np.sin(2*np.pi*t/T))
                     )

    # Set the target source for beamforming
    target_source = source1
    target_angle = np.arctan2(target_source.coordinates[1], target_source.coordinates[0])
    print(target_angle)
    # Create an array
    spacing = lamb/2
    receiver_number = 15
    receiver1 = Receiver(name="Receiver_1", sources=[source1, source2], coordinates=np.array([0, 0]))
    array1 = Simple_array(name="Array_1", 
                          coordinates=np.array([0, 0]),
                          sources=[source1, source2], 
                          receiver_number=receiver_number, 
                          angle=0, 
                          spacing=spacing)
    
    # Create an environment and add sources and arrays
    env = Environment(sources=[source1,source2], receivers=[receiver1], arrays=[array1], everyone_ears_everywhere=True)
    env.show_environment()

    # Calculate time window for plotting
    t_propagation = distance/c
    delta_t_max = (receiver_number-1)*spacing/c
    time_window = (t_propagation-2*delta_t_max, t_propagation+2*delta_t_max)
    t = np.linspace(t_propagation-delta_t_max, t_propagation+delta_t_max, 1000)

    #
    array1.plot_each_signal(time_window=(t_propagation-2*delta_t_max, t_propagation+2*delta_t_max), caracteristic_time=T)
    array1.plot_beamformed_and_target_signal(target_source=target_source, time_window=(t_propagation-2*delta_t_max, t_propagation+2*delta_t_max), caracteristic_time=T)
    array1.plot_energy_vs_angle(time_window=(t_propagation-2*delta_t_max, t_propagation+2*delta_t_max), caracteristic_time=T)

    