import numpy as np
from collections.abc import Callable
import matplotlib.pyplot as plt

margin_factor = 10  # Factor to have margin on the characteristic times

class Signal:
    def __init__(self, signal_function: Callable[[float], float]):
        self.signal_function = signal_function

    def __call__(self, t: float) -> float:
        return self.signal_function(t)

    def __add__(self, other):
        if isinstance(other, Signal):
            return Signal(lambda t: self.signal_function(t) + other.signal_function(t))
        else:
            raise ValueError("Can only add another Signal instance.")

    def __mul__(self, other):
        if isinstance(other, Signal):
            return Signal(lambda t: self.signal_function(t) * other.signal_function(t))
        if isinstance(other, (int, float)):
            return Signal(lambda t: self.signal_function(t) * other)
        else:
            raise ValueError("Can only multiply by a scalar (int or float) or another Signal instance.")

    def energy(self, time_window:tuple[float,float], caracteristic_time:float):
        t = np.linspace(time_window[0], time_window[1], int(margin_factor*(time_window[1]-time_window[0])/caracteristic_time)) # the factor margin_factor is to have margin on the caracteristic time and is arbitrary
        return np.sum([self.signal_function(t_)**2 for t_ in t])

    def plot(self, time_window:tuple[float,float], caracteristic_time:float, plot_title:str="Signal Plot"):
        t = np.linspace(time_window[0], time_window[1], int(margin_factor*(time_window[1]-time_window[0])/caracteristic_time)) # the factor margin_factor is to have margin on the caracteristic time and is arbitrary
        signal_values = [self.signal_function(t_) for t_ in t]
        plt.plot(t, signal_values)
        plt.title(plot_title)
        plt.xlabel("Time (s)")
        plt.ylabel("Amplitude")
        plt.grid()
        plt.show()

if __name__ == "__main__":
    # Example usage
    signal1 = Signal(lambda t: np.sin(2 * np.pi * 1 * t))  # 1 Hz sine wave
    signal2 = Signal(lambda t: np.cos(2 * np.pi * 1 * t))  # 1 Hz cosine wave

    combined_signal = signal1 + signal2
    multiplied_signal = signal1 * 2

    time_window = (0, 2)  # 2 seconds
    caracteristic_time = 0.01  # 10 ms


    print("Energy of combined signal:", combined_signal.energy(time_window, caracteristic_time))
    print("Energy of multiplied signal:", multiplied_signal.energy(time_window, caracteristic_time))

    combined_signal.plot(time_window, caracteristic_time)
    multiplied_signal.plot(time_window, caracteristic_time)