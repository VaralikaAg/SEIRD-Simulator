import numpy as np

np.random.seed(1)
# --- Minimal Mockup for Utility Functions ---
# Replaces cvu.choose_r and cvu.n_poisson
def minimal_poisson(lam, size):
    """Minimal wrapper for numpy Poisson draw."""
    return np.random.poisson(lam=lam, size=size)
    
def minimal_choose_r(max_n, n):
    """Minimal random choice with replacement."""
    return np.random.randint(0, max_n, n)
# ---------------------------------------------

def make_random_contacts(pop_size: int, avg_contacts: float) -> tuple[np.ndarray, np.ndarray]:
    '''
    Make random static contacts for a single layer as an edgelist.
    (Simplified version of make_random_contacts)
    '''
    # Assume 1.2x overshoot for drawing contacts
    n_all_contacts = int(pop_size * avg_contacts * 1.2) 
    
    # Choose targets for a large pool of potential contacts
    all_targets = minimal_choose_r(max_n=pop_size, n=n_all_contacts)

    # Determine how many contacts each person will have (Poisson distribution)
    p_count = minimal_poisson(avg_contacts, pop_size)
    
    p1 = []
    p2 = []
    current_idx = 0
    for p_id in range(pop_size):
        n_contacts = p_count[p_id]
        
        # Ensure we don't exceed the pre-calculated pool (simulating overshoot)
        n_contacts = min(n_contacts, len(all_targets) - current_idx)
        
        these_targets = all_targets[current_idx:current_idx + n_contacts]
        current_idx += n_contacts
        
        p1.extend([p_id] * n_contacts)
        p2.extend(these_targets.tolist())

    return np.array(p1, dtype=int), np.array(p2, dtype=int)


def make_microstructured_contacts(pop_size: int, cluster_size: float) -> tuple[np.ndarray, np.ndarray]:
    '''
    Create microstructured contacts (households/clusters).
    (Simplified version of make_microstructured_contacts)
    '''
    p1 = []
    p2 = []
    n_remaining = pop_size
    
    current_pop_idx = 0
    while n_remaining > 0:
        # Sample the cluster size (Poisson-sampled)
        this_cluster = minimal_poisson(cluster_size, 1)[0]
        this_cluster = min(this_cluster, n_remaining)
        
        if this_cluster == 0:
            # If a cluster of size 0 is sampled, break if the remaining population is also 0
            if n_remaining == 0:
                break
            # Otherwise, ensure we assign at least 1 person to a cluster
            this_cluster = min(1, n_remaining)

        # Indices of people in this cluster
        cluster_indices = np.arange(current_pop_idx, current_pop_idx + this_cluster)
        
        # Add **symmetric pairwise** contacts within the cluster
        for i in range(this_cluster):
            source = cluster_indices[i]
            # Targets are everyone else in the cluster (to ensure symmetry by only adding i->j where i < j)
            for j in range(i + 1, this_cluster):
                target = cluster_indices[j]
                p1.append(source)
                p2.append(target)
                # Add the symmetric edge (target -> source)
                p1.append(target)
                p2.append(source)

        current_pop_idx += this_cluster
        n_remaining -= this_cluster

    return np.array(p1, dtype=int), np.array(p2, dtype=int)