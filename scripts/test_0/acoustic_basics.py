import numpy as np
import matplotlib.pyplot as plt
from signals import Signal

c=343  # Speed of sound in air in m/s

class Source:
    def __init__(self,
                    name: str,
                    coordinates:np.ndarray=np.array([0, 0]),
                    signal: Signal=Signal(lambda t: 0)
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
        return Signal(lambda t: source.signal(t-time_delay))

    def receive_all_sources(self):
        return sum([self.receive_single_source(source) for source in self.sources], Signal(lambda t: 0))

