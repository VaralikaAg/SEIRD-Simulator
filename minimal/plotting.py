from __future__ import annotations

import matplotlib.pyplot as plt
import pandas as pd


def plot_results(df: pd.DataFrame, show: bool = True, save_path: str | None = None) -> plt.Figure:
    """
    Plot core time series from MinimalSim results.

    Panels:
    - S, E, I, R, D (lines)
    - new_infections and new_deaths (bars)

    Args:
        df: DataFrame returned by MinimalSim.run()
        show: if True, plt.show() at the end
        save_path: if provided, save the figure to this path

    Returns:
        Matplotlib Figure
    """

    fig, axes = plt.subplots(2, 1, figsize=(10, 6), sharex=True)

    # SEIRD compartments
    ax = axes[0]
    ax.plot(df['day'], df['S'], label='S', linewidth=2)
    ax.plot(df['day'], df['E'], label='E', linewidth=2)
    ax.plot(df['day'], df['I'], label='I', linewidth=2)
    ax.plot(df['day'], df['R'], label='R', linewidth=2)
    # Plot deaths if the column exists
    if 'D' in df.columns:
        ax.plot(df['day'], df['D'], label='D', linewidth=2, color='black', linestyle='--')
    ax.set_ylabel('Count')
    ax.set_title('SEIRD compartments')
    ax.legend(loc='best')
    ax.grid(True, alpha=0.3)

    # Daily events
    ax = axes[1]
    ax.bar(df['day'], df['new_infections'], alpha=0.6, label='new_infections', color='steelblue')
    # Plot deaths if the column exists
    if 'new_deaths' in df.columns:
        ax.bar(df['day'], df['new_deaths'], alpha=0.6, label='new_deaths', color='red')
    ax.set_xlabel('Day')
    ax.set_ylabel('Daily count')
    ax.set_title('Daily infections and deaths')
    ax.legend(loc='best')
    ax.grid(True, alpha=0.3)

    fig.tight_layout()

    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches='tight')
    if show:
        plt.show()
    return fig