import numpy as np
import pandas as pd
from minimal.people import MinimalPerson, MinimalContacts # Import agents and container
from minimal.contacts import make_random_contacts, make_microstructured_contacts # Import contact functions

def make_popdict(pop_size: int, contact_config: dict, rng: np.random.Generator) -> dict:
    '''
    Generate agent attributes (UID, age, sex) and all contact layers.
    (Simplified version of make_randpop and make_hybrid_contacts)
    '''
    
    # --- 1. Generate Core Attributes (Simplified: No data loading) ---
    uids = np.arange(pop_size, dtype=int)
    
    # Simulate age distribution (e.g., uniform random ages 0-80)
    ages = rng.uniform(0, 80, pop_size)
    
    # Simulate sex (0=female, 1=male)
    sexes = rng.binomial(1, 0.5, pop_size) 
    
    # --- 2. Generate Contacts (Simplified Hybrid: 'h' and 'c' layers) ---
    
    all_contacts = MinimalContacts()
    layer_keys = []

    # Household/Microstructure layer ('h') - uses make_microstructured_contacts
    if 'h' in contact_config:
        h_size = contact_config['h'] 
        h_p1, h_p2 = make_microstructured_contacts(pop_size, h_size)
        all_contacts.add_layer('h', h_p1, h_p2)
        layer_keys.append('h')
        
    # Community/Random layer ('c') - uses make_random_contacts
    if 'c' in contact_config:
        c_avg = contact_config['c']
        c_p1, c_p2 = make_random_contacts(pop_size, c_avg)
        all_contacts.add_layer('c', c_p1, c_p2)
        layer_keys.append('c')
        
    # Add simplified school ('s') layer - targets ages 5-18
    if 's' in contact_config:
        s_avg = contact_config['s']
        school_inds = np.where((ages >= 5) & (ages < 18))[0]
        
        # Only create contacts among the school population
        s_p1_temp, s_p2_temp = make_random_contacts(len(school_inds), s_avg)
        
        # Map back to global UIDs
        s_p1 = school_inds[s_p1_temp]
        s_p2 = school_inds[s_p2_temp]
        
        all_contacts.add_layer('s', s_p1, s_p2)
        layer_keys.append('s')
        
    popdict = {
        'uid': uids,
        'age': ages,
        'sex': sexes,
        'contacts': all_contacts,
        'layer_keys': layer_keys,
    }
    
    return popdict

def make_people(sim) -> list[MinimalPerson]:
    '''
    Make the actual agents for the simulation.
    (Simplified Sim.make_people equivalent)
    '''
    pop_size = sim['pop_size']
    rand_seed = sim['seed']
    contact_config = sim['contacts']
    
    # Use the simulation's RNG to ensure reproducibility
    rng = np.random.default_rng(rand_seed)
    
    # 1. Generate core population data and contacts
    popdict = make_popdict(pop_size, contact_config, rng)
    
    # 2. Create list of Person objects from popdict
    people = []
    for i in range(pop_size):
        person = MinimalPerson(
            uid=popdict['uid'][i], 
            age=popdict['age'][i],
            sex=popdict['sex'][i]
        )
        people.append(person)

    # 3. Attach contacts data (In full CovaSim this is done in a complex People.initialize method, 
    # but here we attach the essential data to the sim for later use)
    sim.people_contacts = popdict['contacts']
    sim.layer_keys = popdict['layer_keys']

    return people