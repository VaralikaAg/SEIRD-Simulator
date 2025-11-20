# SEIRD Simulator

A stochastic individual-based (agent-based) SEIRD epidemic simulator with age-based probabilities. This is a simplified version of Covasim designed for educational purposes and rapid prototyping.

## Overview

The simulator implements a **SEIRD model** (Susceptible → Exposed → Infectious → Recovered/Dead) with the following features:

- **Individual-based (agent-based)**: Each person is modeled as a separate agent
- **Age-based probabilities**: Susceptibility, recovery, and death probabilities vary by age
- **Contact network layers**: Multiple contact layers (household, community, school)
- **Stochastic**: All transitions are probabilistic

## Model Logic

### Disease States (SEIRD)

Each person can be in one of five states:

1. **S (Susceptible)**: Healthy and can be infected
2. **E (Exposed)**: Infected but not yet infectious (latent period)
3. **I (Infectious)**: Can transmit the disease to others
4. **R (Recovered)**: Recovered and immune (no longer infectious)
5. **D (Dead)**: Died from the disease (permanently removed)

### Transmission (S → E)

Transmission occurs through contact networks:

1. **Contact layers**: The simulation uses multiple contact layers:
   - **'h' (Household)**: Small clusters where everyone contacts everyone (microstructured)
   - **'c' (Community)**: Random contacts between people
   - **'s' (School)**: Random contacts among school-aged children (5-18)

2. **Transmission probability**:
   ```
   p_trans_base = 1 - exp(-beta)
   p_trans_age = p_trans_base * susceptibility_multiplier[age]
   ```
   - `beta`: Base transmission rate per contact per day
   - Age-based susceptibility multipliers:
     - Children (0-9): 0.34× less susceptible
     - Adults (20-59): 1.0× baseline
     - Older adults (60+): 1.24-1.47× more susceptible

3. **Per-contact transmission**: For each contact between an infectious source and susceptible target, infection occurs with probability `p_trans_age`.

### Disease Progression

#### E → I (Exposed to Infectious)

- After exposure, person enters latent period
- Duration sampled from geometric distribution with mean `sigma_days`
- When `days_to_E_to_I` reaches 0, person becomes infectious

#### I → R or I → D (Infectious to Recovered or Dead)

- Infectious period duration sampled from geometric distribution with mean `gamma_days`
- When `days_to_I_to_R` reaches 0:
  - **Death probability**: Age-based CFR (Case Fatality Rate)
    - Children (0-9): 0.2 (20%)
    - Young adults (10-29): 0.0002-0.001 (0.02%-0.1%)
    - Middle-aged (30-59): 0.0032-0.0265 (0.32%-2.65%)
    - Older adults (60-79): 0.0766-0.2439 (7.66%-24.39%)
    - Very old (80+): 0.8292-0.46190 (82.92%-46.19%)
  - **Recovery probability**: `1 - death_probability`
  - Outcome determined by random draw: `random() < CFR` → death, else → recovery

### Age-Based Probabilities

All age-based parameters are defined in `params.py`:

- **Susceptibility (S → E)**: Odds ratios affecting transmission probability
- **Death (I → D)**: Case fatality rates by age group
- **Recovery (I → R)**: Automatically computed as `1 - death_probability`

Age groups: `[0, 10, 20, 30, 40, 50, 60, 70, 80, 90]` (lower age limits)

## File Structure

```
/
├── __init__.py              # Package initialization
├── README.md                # This file
├── sim.py                   # Main simulation class (Sim)
├── people.py                # Agent classes (Person, Contacts)
├── population.py            # Population generation (make_people, make_popdict)
├── contacts.py              # Contact network generation (make_random_contacts, make_microstructured_contacts)
├── params.py                # Age-based parameters (susceptibility, death, recovery)
├── plotting.py              # Visualization functions (plot_results)
└── examples/
    └── run.py               # Example usage script
```

### File Descriptions

#### `sim.py`
- **Sim class**: Main simulation controller
- **Key methods**:
  - `__init__()`: Initialize simulation with parameters
  - `_step()`: Perform one simulation day (transmission + progression)
  - `run()`: Run full simulation and return results DataFrame
  - `_recount()`: Count people in each compartment

#### `people.py`
- **Person**: Individual agent class
  - Attributes: `uid`, `age`, `sex`, state flags (`susceptible`, `exposed`, `infectious`, `recovered`, `dead`)
  - Transition timers: `days_to_E_to_I`, `days_to_I_to_R`
- **Contacts**: Container for contact network layers

#### `population.py`
- **make_people()**: Create list of Person agents
- **make_popdict()**: Generate population attributes and contact networks
- Handles age distribution, contact layer creation

#### `contacts.py`
- **make_random_contacts()**: Create random contact network (community layer)
  - Each person gets Poisson-distributed number of contacts
- **make_microstructured_contacts()**: Create clustered contacts (household layer)
  - People grouped into clusters (households)
  - All-to-all contacts within each cluster

#### `params.py`
- Provides age-based susceptibility and death probabilities

#### `plotting.py`
- Visualization utilities (`plot_results`)

## How to Run

### Running the Example

```bash
# From the project root directory
python -m .examples.run
```

Or from within Python:

```python
from .examples.run import main
main()
```

## Parameters

### Core Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `pop_size` | int | 5000 | Total population size |
| `n_days` | int | 90 | Number of days to simulate |
| `beta` | float | 0.016 | Transmission rate per contact per day |
| `sigma_days` | float | 4.5 | Average latent period (E → I) in days |
| `gamma_days` | float | 7.0 | Average infectious period (I → R/D) in days |
| `death_prob` | float | 0.02 | Default case fatality rate (fallback) |
| `init_infected` | int | 10 | Initial number of infectious people |
| `seed` | int \| None | 1 | Random seed for reproducibility |

### Contact Configuration

Set `sim.contacts` before running:

```python
sim.contacts = {
    'h': 3,   # Household layer: average household size
    'c': 10,  # Community layer: average contacts per person
}
```

- **'h' (Household)**: Creates microstructured clusters (households)
  - Each person contacts everyone in their household
  - Value is average household size
- **'c' (Community)**: Random contacts throughout population
  - Value is average number of community contacts per person

## Mathematical Details

This section provides the mathematical foundation of the SEIRD model, following the agent-based modeling framework described in [PLOS Computational Biology (2021)](https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1009149).

### 1. Deterministic ODE Formulation (Reference)

The standard deterministic SEIRD model is described by the following system of ordinary differential equations:

$$
\begin{align}
\frac{dS}{dt} &= -\frac{\beta S I}{N}, \\
\frac{dE}{dt} &= \frac{\beta S I}{N} - \sigma E, \\
\frac{dI}{dt} &= \sigma E - \gamma I, \\
\frac{dR}{dt} &= (1 - \mu) \gamma I, \\
\frac{dD}{dt} &= \mu \gamma I,
\end{align}
$$

where:
- $N = S + E + I + R + D$ is the total population size
- $\beta$ is the transmission rate (contacts per person per day × probability of transmission per contact)
- $\sigma = 1/\tau_E$ is the rate at which exposed individuals become infectious (inverse of latent period)
- $\gamma = 1/\tau_I$ is the recovery rate (inverse of infectious period)
- $\mu$ is the case fatality rate (probability of death given infection)

The basic reproduction number is:

$$
R_0 = \frac{\beta}{\gamma}
$$

### 2. Stochastic Individual-Based Formulation

Our implementation uses a **stochastic, discrete-time, individual-based (agent-based)** model where each person $i$ is an independent agent with state $X_i(t) \in \{S, E, I, R, D\}$.

#### State Transitions

For each person $i$ at time $t$:

**S → E (Infection)**:
$$
P(X_i(t+1) = E \mid X_i(t) = S) = 1 - \prod_{j \in \mathcal{C}_i(t)} \left(1 - p_{ij}(t)\right)
$$

where:
- $\mathcal{C}_i(t)$ is the set of infectious contacts of person $i$ at time $t$
- $p_{ij}(t)$ is the probability that person $i$ becomes infected by person $j$ in one time step

**E → I (Latent to Infectious)**:
$$
P(X_i(t+1) = I \mid X_i(t) = E, \tau_E^i = k) = \begin{cases}
1 & \text{if } k = 0 \\
0 & \text{otherwise}
\end{cases}
$$

where $\tau_E^i \sim \text{Geometric}(p_E)$ is the latent period duration for person $i$.

**I → R or I → D (Recovery or Death)**:
$$
P(X_i(t+1) = R \mid X_i(t) = I, \tau_I^i = 0) = 1 - \mu_i
$$

$$
P(X_i(t+1) = D \mid X_i(t) = I, \tau_I^i = 0) = \mu_i
$$

where:
- $\tau_I^i \sim \text{Geometric}(p_I)$ is the infectious period duration
- $\mu_i$ is the age-specific case fatality rate for person $i$

### 3. Age-Structured Model

The model incorporates age-dependent parameters. Let $a_i$ denote the age of person $i$, and $A = \{0, 10, 20, \ldots, 90\}$ be the age group boundaries.

#### Age-Dependent Transmission

The transmission probability between infectious person $j$ and susceptible person $i$ is:

$$
p_{ij}(t) = \beta_{\text{base}} \cdot \xi(a_i) \cdot \mathbf{1}[X_j(t) = I] \cdot \mathbf{1}[(i,j) \in \mathcal{E}(t)]
$$

where:
- $\beta_{\text{base}} = 1 - e^{-\beta}$ is the base transmission probability per contact
- $\xi(a_i)$ is the age-specific susceptibility multiplier (odds ratio)
- $\mathcal{E}(t)$ is the contact network at time $t$ (edges between people)
- $\mathbf{1}[\cdot]$ is the indicator function

The susceptibility multipliers are defined as:
$$
\xi(a) = \begin{cases}
0.34 & \text{if } a \in [0, 10) \\
0.67 & \text{if } a \in [10, 20) \\
1.00 & \text{if } a \in [20, 60) \\
1.24 & \text{if } a \in [60, 70) \\
1.47 & \text{if } a \geq 70
\end{cases}
$$

#### Age-Dependent Case Fatality Rate

The case fatality rate for person $i$ is:

$$
\mu_i = \mu(a_i) = \mu_k \quad \text{if } a_i \in [A_k, A_{k+1})
$$

where $\mu_k$ are age-specific CFRs defined in `params.py`.

### 4. Contact Network Mathematics

The model uses **multi-layer contact networks** where edges represent potential transmission routes.

#### Network Layers

For each layer $L \in \{h, c, s\}$ (household, community, school):

$$
\mathcal{G}_L = (V, \mathcal{E}_L)
$$

where:
- $V = \{1, 2, \ldots, N\}$ is the set of all people (vertices)
- $\mathcal{E}_L$ is the set of edges (contacts) in layer $L$

#### Household Layer (Microstructured)

Households are created by partitioning the population into clusters. For a household of size $k$:

$$
\mathcal{E}_h = \{(i,j) : i, j \in H_k, i \neq j\}
$$

where $H_k$ is a household cluster. Household sizes follow a Poisson distribution:

$$
k \sim \text{Poisson}(\lambda_h)
$$

#### Community Layer (Random)

Community contacts are generated randomly with expected degree:

$$
\mathbb{E}[d_i^c] = \lambda_c
$$

where $d_i^c$ is the degree (number of contacts) of person $i$ in the community layer. The actual degree follows:

$$
d_i^c \sim \text{Poisson}(\lambda_c)
$$

#### Aggregated Contact Network

The overall contact network is the union of all layers:

$$
\mathcal{E}(t) = \bigcup_{L \in \{h, c, s\}} \mathcal{E}_L
$$

### 5. Probability Distributions

#### Transition Probabilities from Exponential Distributions

The continuous-time exponential distribution is discretized to daily probabilities.

**Latent Period (E → I)**:
- Continuous: $\tau_E \sim \text{Exponential}(\sigma)$, where $\sigma = 1/\bar{\tau}_E$
- Discrete: $\tau_E^d \sim \text{Geometric}(p_E)$, where $p_E = 1 - e^{-1/\bar{\tau}_E}$

The probability of transitioning on day $k$ is:
$$
P(\tau_E^d = k) = p_E (1-p_E)^{k-1}, \quad k = 1, 2, \ldots
$$

with mean $\mathbb{E}[\tau_E^d] = 1/p_E = \bar{\tau}_E$.

**Infectious Period (I → R/D)**:
- Continuous: $\tau_I \sim \text{Exponential}(\gamma)$, where $\gamma = 1/\bar{\tau}_I$
- Discrete: $\tau_I^d \sim \text{Geometric}(p_I)$, where $p_I = 1 - e^{-1/\bar{\tau}_I}$

#### Transmission Probability Derivation

The per-contact transmission probability is derived from the continuous-time transmission rate $\beta$:

$$
p_{\text{trans}} = 1 - e^{-\beta}
$$

This follows from modeling transmission as a Poisson process with rate $\beta$. Over a time interval $\Delta t = 1$ day:

$$
P(\text{transmission in } \Delta t) = 1 - e^{-\beta \Delta t} = 1 - e^{-\beta}
$$

With age-dependent susceptibility:

$$
p_{\text{trans}}(a_i) = (1 - e^{-\beta}) \cdot \xi(a_i)
$$

### 6. Stochastic Process Details

#### Daily Simulation Step

For each time step $t$:

1. **Transmission Phase**: For each susceptible person $i$ and each infectious contact $j$:
   - Sample infection: $U \sim \text{Uniform}(0,1)$
   - If $U < p_{ij}(t)$, then $X_i(t+1) = E$

2. **Progression Phase**:
   - **E → I**: For each exposed person $i$, decrement $\tau_E^i$. If $\tau_E^i = 0$, set $X_i(t+1) = I$ and sample $\tau_I^i \sim \text{Geometric}(p_I)$
   - **I → R/D**: For each infectious person $i$, decrement $\tau_I^i$. If $\tau_I^i = 0$:
     - Sample outcome: $U \sim \text{Uniform}(0,1)$
     - If $U < \mu_i$, then $X_i(t+1) = D$, else $X_i(t+1) = R$

#### Expected Values

The expected number of new infections at time $t$ is:

$$
\mathbb{E}[\Delta E(t)] = \sum_{i: X_i(t) = S} \left(1 - \prod_{j \in \mathcal{C}_i(t)} (1 - p_{ij}(t))\right)
$$

The expected number of transitions E → I is:

$$
\mathbb{E}[\Delta I(t)] = \sum_{i: X_i(t) = E} p_E \cdot \mathbf{1}[\tau_E^i > 0]
$$

### 7. Reproduction Number

For the age-structured model, the effective reproduction number is:

$$
R_e(t) = \frac{\beta_{\text{base}} \bar{d} \bar{\tau}_I S(t)}{N}
$$

where:
- $\bar{d}$ is the average degree in the contact network
- $\bar{\tau}_I$ is the average infectious period
- $S(t)/N$ is the proportion susceptible

With age structure:

$$
R_e(t) = \frac{\beta_{\text{base}} \bar{d} \bar{\tau}_I}{N} \sum_{a} \xi(a) S_a(t)
$$

where $S_a(t)$ is the number of susceptible people in age group $a$.

### 8. Key Mathematical Relationships

**Transition Probabilities**:
$$
p_E = 1 - e^{-1/\bar{\tau}_E}, \quad p_I = 1 - e^{-1/\bar{\tau}_I}
$$

**Transmission Probability**:
$$
p_{\text{trans}}(a) = (1 - e^{-\beta}) \cdot \xi(a)
$$

**Recovery Probability**:
$$
P(\text{Recovery} \mid \text{Infection}, a) = 1 - \mu(a)
$$

**Expected Infectious Contacts**:
$$
\mathbb{E}[\text{Contacts}] = \sum_{L} \lambda_L = \lambda_h + \lambda_c + \lambda_s
$$

where $\lambda_L$ is the expected degree in layer $L$.