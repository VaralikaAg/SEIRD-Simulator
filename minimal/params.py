"""
Parameters for MinimalSim, including age-based probabilities.

Based on Covasim's get_prognoses function, adapted for minimal SEIRD model.
"""

import numpy as np


def get_age_params():
    """
    Get all age-based parameters for MinimalSim.
    
    Returns:
        dict: Dictionary with age_cutoffs and various probability arrays
    """
    age_cutoffs = np.array([0, 10, 20, 30, 40, 50, 60, 70, 80, 90])  # Lower age limits
    
    return {
        'age_cutoffs': age_cutoffs,
        # Susceptibility odds ratios (relative to baseline)
        # From Zhang et al., https://science.sciencemag.org/content/early/2020/05/04/science.abb8001
        'sus_ORs': np.array([
            0.34,   # 0-9 (children less susceptible)
            0.67,   # 10-19
            1.00,   # 20-29 (baseline)
            1.00,   # 30-39
            1.00,   # 40-49
            1.00,   # 50-59
            1.24,   # 60-69 (older adults more susceptible)
            1.47,   # 70-79
            1.47,   # 80-89
            1.47,   # 90+
        ]),
        # Death probabilities (CFR/IFR) - probability of dying given infection
        # From O'Driscoll et al., https://www.nature.com/articles/s41586-020-2918-0
        # and Brazeau et al., https://www.imperial.ac.uk/mrc-global-infectious-disease-analysis/covid-19/report-34-ifr/
        'death_probs': np.array([
            0.2,      # 0-9
            0.0002,   # 10-19
            0.0010,   # 20-29
            0.0032,   # 30-39
            0.0098,   # 40-49
            0.0265,   # 50-59
            0.0766,   # 60-69
            0.2439,   # 70-79
            0.8292,   # 80-89
            0.46190,  # 90+
        ]),
        # Recovery probabilities (complement of death_probs)
        # Probability of recovering given infection (I -> R)
        'recovery_probs': None,  # Will be computed as 1 - death_probs
    }


def get_age_death_probs():
    """
    Get age-based infection fatality rates (IFR) by age group.
    
    These are overall probabilities of dying given infection (CFR/IFR).
    
    Returns:
        dict: Dictionary with age_cutoffs and death_probs arrays
    """
    params = get_age_params()
    return {
        'age_cutoffs': params['age_cutoffs'],
        'death_probs': params['death_probs'],
    }


def get_age_susceptibility():
    """
    Get age-based susceptibility odds ratios.
    
    Returns:
        dict: Dictionary with age_cutoffs and sus_ORs arrays
    """
    params = get_age_params()
    return {
        'age_cutoffs': params['age_cutoffs'],
        'sus_ORs': params['sus_ORs'],
    }


def _get_age_bin_idx(age: float, age_cutoffs: np.ndarray) -> int:
    """
    Helper function to find age bin index for a given age.
    
    Args:
        age: Person's age in years
        age_cutoffs: Array of age cutoffs (lower limits)
    
    Returns:
        int: Index into the age bin arrays
    """
    age_int = int(age)
    bin_idx = np.searchsorted(age_cutoffs, age_int, side='right') - 1
    return max(0, min(bin_idx, len(age_cutoffs) - 1))


def get_death_prob_by_age(age: float, age_death_probs: dict | None = None) -> float:
    """
    Get death probability (CFR/IFR) for a given age.
    
    Args:
        age: Person's age in years
        age_death_probs: Optional dict with age_cutoffs and death_probs.
                        If None, uses default values.
    
    Returns:
        float: Death probability (CFR) for this age group
    """
    if age_death_probs is None:
        age_death_probs = get_age_death_probs()
    
    age_cutoffs = age_death_probs['age_cutoffs']
    death_probs = age_death_probs['death_probs']
    bin_idx = _get_age_bin_idx(age, age_cutoffs)
    
    return float(death_probs[bin_idx])


def get_susceptibility_by_age(age: float, age_sus_params: dict | None = None) -> float:
    """
    Get susceptibility multiplier (odds ratio) for a given age.
    
    This is a multiplier applied to transmission probability.
    Values < 1.0 mean less susceptible, > 1.0 mean more susceptible.
    
    Args:
        age: Person's age in years
        age_sus_params: Optional dict with age_cutoffs and sus_ORs.
                       If None, uses default values.
    
    Returns:
        float: Susceptibility multiplier (odds ratio) for this age group
    """
    if age_sus_params is None:
        age_sus_params = get_age_susceptibility()
    
    age_cutoffs = age_sus_params['age_cutoffs']
    sus_ORs = age_sus_params['sus_ORs']
    bin_idx = _get_age_bin_idx(age, age_cutoffs)
    
    return float(sus_ORs[bin_idx])


def get_recovery_prob_by_age(age: float, age_death_probs: dict | None = None) -> float:
    """
    Get recovery probability (complement of death probability) for a given age.
    
    This is the probability of recovering (I -> R) given infection.
    Recovery probability = 1 - death_probability
    
    Args:
        age: Person's age in years
        age_death_probs: Optional dict with age_cutoffs and death_probs.
                        If None, uses default values.
    
    Returns:
        float: Recovery probability (1 - CFR) for this age group
    """
    death_prob = get_death_prob_by_age(age, age_death_probs)
    return float(1.0 - death_prob)


def cfr_to_daily_prob(cfr: float, avg_duration: float) -> float:
    """
    Convert case fatality rate (CFR) to daily death probability.
    
    Uses approximation: daily_prob ≈ CFR / avg_duration
    This ensures that over the average infectious duration, 
    the overall probability of death approximates the CFR.
    
    Args:
        cfr: Case fatality rate (overall probability of death)
        avg_duration: Average infectious period duration in days
    
    Returns:
        float: Daily death probability
    """
    if avg_duration <= 0:
        return 0.0
    return float(cfr / avg_duration)

