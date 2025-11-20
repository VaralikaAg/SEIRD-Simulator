from minimal.sim import MinimalSim
from minimal.plotting import plot_results


def main() -> None:
    # Contact-based stochastic SEIRD example using household/community/school layers
    sim = MinimalSim(
        pop_size=1000,
        n_days=180,
        beta=0.03,           # per-contact transmission strength
        sigma_days=4.5,      # mean latent duration
        gamma_days=7.0,      # mean infectious duration
        death_prob=0.2,     # probability of death when leaving infectious state
        init_infected=1,
        seed=1,
    )
    # Override default contact configuration if desired
    sim.contacts = {'h': 3, 'c': 12, 's': 8}

    results = sim.run()
    plot_results(results, show=True)


if __name__ == '__main__':
    main()