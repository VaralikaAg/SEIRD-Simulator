import numpy as np

class MinimalContacts:
    """A minimal dictionary-like object to hold contacts organized by layer."""
    def __init__(self):
        self._layers = {}
        
    def add_layer(self, name: str, p1: np.ndarray, p2: np.ndarray) -> None:
        """Add an edgelist (p1, p2) for a contact layer."""
        self._layers[name] = {'p1': p1, 'p2': p2}

    def __getitem__(self, key):
        return self._layers[key]
        
    def keys(self):
        return self._layers.keys()

class MinimalPerson:
    """A minimal agent for the individual-based simulation (S, E, I, R, D states)."""
    def __init__(self, uid: int, age: float, sex: int):
        self.uid = uid
        self.age = age
        self.sex = sex
        # Core SEIRD states
        self.susceptible = True
        self.exposed = False
        self.infectious = False
        self.recovered = False
        self.dead = False

        # Days until next state change.
        self.days_to_E_to_I = 0
        self.days_to_I_to_R = 0