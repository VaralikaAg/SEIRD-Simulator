import numpy as np
import pandas as pd
from minimal.population import make_people
from minimal.people import MinimalPerson, MinimalContacts
from minimal.params import (
    get_age_death_probs, 
    get_age_susceptibility,
    get_death_prob_by_age, 
    get_susceptibility_by_age,
    get_recovery_prob_by_age,
    cfr_to_daily_prob
)


class MinimalSim:
    """
    A minimal, **stochastic individual-based (agent-based) SEIRD-like simulator**.

    Features age-based probabilities for:
    - Susceptibility (S -> E): Age-based multipliers affect transmission probability
    - Recovery (I -> R): Age-based recovery probabilities (complement of death probabilities)
    - Death (I -> D): Age-based case fatality rates

    Core parameters (all required):
    - pop_size (N): total population size
    - n_days (T): number of days to simulate
    - beta (transmission rate per day per contact): Base S -> E rate, modified by age-based susceptibility
    - sigma_days: average latent period (E -> I)
    - gamma_days: average infectious period (I -> R or I -> D)
    - death_prob: default case fatality rate (CFR) - fallback probability if age-based lookup fails
    - init_infected: initial infectious count
    - seed: RNG seed (crucial for reproducibility in stochastic models)

    Results: pandas DataFrame with columns: day, S, E, I, R, D, new_infections, new_deaths
    """

    def __init__(
        self,
        pop_size: int = 5000,
        n_days: int = 90,
        beta: float = 0.016,
        sigma_days: float = 4.5,
        gamma_days: float = 7.0,
        death_prob: float = 0.02,
        init_infected: int = 10,
        seed: int | None = 1,
    ) -> None:
        # Input validation (removed for brevity, assumed from original)

        self.pop_size = int(pop_size)
        self.n_days = int(n_days)
        self.beta = float(beta)
        self.sigma_days = float(sigma_days)
        self.gamma_days = float(gamma_days)
        self.death_prob = float(death_prob)  # Default/fallback CFR
        self.init_infected = int(init_infected)
        self.seed = seed
        
        # Use a consistent RNG for all stochastic draws
        self.rng = np.random.default_rng(self.seed)

        # Transition probabilities (from exponential to discrete per-day)
        self.p_EI = 1.0 - np.exp(-1.0 / self.sigma_days)  # E -> I probability per day
        self.p_IR = 1.0 - np.exp(-1.0 / self.gamma_days)  # I -> R probability per day (recovery)
        
        # Load age-based parameters
        self.age_death_probs = get_age_death_probs()
        self.age_sus_params = get_age_susceptibility()
        
        # Convert default CFR to daily death probability (for fallback)
        self.p_ID_default = cfr_to_daily_prob(self.death_prob, self.gamma_days)
        
        # Contacts configuration: simple default if not overridden later via attributes before run
        self.contacts = {'h': 3, 'c': 10}

        # Create agents and attach contacts via minimal.population
        self.people: list[MinimalPerson] = make_people(self)

        # Seed initial infections randomly among susceptibles
        sus_inds = [p.uid for p in self.people if p.susceptible]
        n_seed = min(self.init_infected, len(sus_inds))
        if n_seed > 0:
            seed_uids = self.rng.choice(sus_inds, size=n_seed, replace=False)
            for uid in seed_uids:
                person = self.people[uid]
                person.susceptible = False
                person.exposed = False
                person.infectious = True
                person.recovered = False
                person.dead = False
                person.days_to_I_to_R = int(self.rng.geometric(self.p_IR))

        # Initialize counts from state
        self._recount()
        self._results: pd.DataFrame | None = None

    # Allow dict-style access needed by minimal.population.make_people
    def __getitem__(self, key):
        if key == 'pop_size':
            return self.pop_size
        if key == 'seed':
            return self.seed
        if key == 'contacts':
            return self.contacts
        raise KeyError(key)

    def _recount(self) -> None:
        self.S_count = sum(1 for p in self.people if p.susceptible)
        self.E_count = sum(1 for p in self.people if p.exposed)
        self.I_count = sum(1 for p in self.people if p.infectious)
        self.R_count = sum(1 for p in self.people if p.recovered)
        self.D_count = sum(1 for p in self.people if p.dead)

    def _step(self) -> tuple[int, int]:
        """
        Perform one simulation step (classic SEIRD).
        Returns: (new_infections, new_deaths)
        """
        new_infections = 0

        # --- 1) Transmission (S -> E) ---
        # Base transmission probability
        p_trans_base = 1.0 - np.exp(-self.beta)
        susceptible = np.array([p.susceptible for p in self.people])
        infectious = np.array([p.infectious for p in self.people])

        for lkey in getattr(self, 'layer_keys', []):
            layer = self.people_contacts[lkey]
            p1, p2 = layer['p1'], layer['p2']
            src_mask = infectious[p1]
            tgt_mask = susceptible[p2]
            if not np.any(src_mask & tgt_mask):
                continue
            
            # For each potential target, apply age-based susceptibility
            candidate_targets = p2[src_mask & tgt_mask]
            if len(candidate_targets) == 0:
                continue
            
            # Apply age-based susceptibility to transmission probability
            transmission_probs = []
            for uid in candidate_targets:
                person = self.people[uid]
                # Get age-based susceptibility multiplier
                if hasattr(person, 'age') and person.age is not None:
                    sus_mult = get_susceptibility_by_age(person.age, self.age_sus_params)
                elif hasattr(person, 'susceptibility') and person.susceptibility is not None:
                    sus_mult = float(person.susceptibility)
                else:
                    sus_mult = 1.0  # Default: no modification
                
                # Apply susceptibility multiplier to base transmission probability
                p_trans = p_trans_base * sus_mult
                transmission_probs.append(p_trans)
            
            # Sample infections based on age-adjusted probabilities
            transmission_probs = np.array(transmission_probs)
            draws = self.rng.random(len(candidate_targets)) < transmission_probs
            new_targets = np.unique(candidate_targets[draws])

            for uid in new_targets:
                if self.people[uid].susceptible:
                    p = self.people[uid]
                    p.susceptible = False
                    p.exposed = True
                    p.days_to_E_to_I = int(self.rng.geometric(self.p_EI))
            new_infections += len(new_targets)

        # --- 2) Progression (E→I, I→R/D) ---
        new_I_to_D = 0
        new_I_to_R = 0

        for person in self.people:
            if person.dead:
                continue

            if person.exposed:
                person.days_to_E_to_I -= 1
                if person.days_to_E_to_I <= 0:
                    person.exposed = False
                    person.infectious = True
                    person.days_to_I_to_R = int(self.rng.geometric(self.p_IR))
            elif person.infectious:
                person.days_to_I_to_R -= 1
                if person.days_to_I_to_R <= 0:
                    # Infectious period ends: determine death vs recovery (I -> R/D)
                    # Use age-based death probability (recovery = 1 - death)
                    if hasattr(person, "age") and person.age is not None:
                        cfr = get_death_prob_by_age(person.age, self.age_death_probs)
                    elif hasattr(person, "death_prob") and person.death_prob is not None:
                        cfr = float(person.death_prob)
                    else:
                        cfr = self.death_prob
                    
                    # Determine outcome: death or recovery
                    if self.rng.random() < cfr:
                        # Person dies (I -> D)
                        person.infectious = False
                        person.dead = True
                        person.recovered = False
                        new_I_to_D += 1
                    else:
                        # Person recovers (I -> R)
                        person.infectious = False
                        person.recovered = True
                        person.dead = False
                        new_I_to_R += 1

        # --- 3) Recount ---
        self._recount()
        return new_infections, new_I_to_D

    def run(self) -> pd.DataFrame:
        records = []
        for t in range(self.n_days):
            new_inf, new_deaths = self._step()

            records.append({
                'day': t,
                'S': self.S_count,
                'E': self.E_count,
                'I': self.I_count,
                'R': self.R_count,
                'D': self.D_count,
                'new_infections': new_inf,
                'new_deaths': new_deaths,
            })

        self._results = pd.DataFrame.from_records(records)
        return self._results