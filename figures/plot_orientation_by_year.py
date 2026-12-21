"""
plot_orientation_by_year.py
Generates a line graph of market / collecting / gameplay orientation
by year (2016–2026) for the thesis.
Output: figures/orientation_by_year.pdf
"""

import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick

# ── Data (from orientation_by_year_1123.csv + 2026 row from production CSV) ──
data = {
    'year':       [2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026],
    'Market':     [39.2, 39.0, 40.9, 42.4, 56.2, 48.7, 47.8, 48.7, 46.7, 56.3, 47.2],
    'Collecting': [21.4, 25.8, 29.0, 32.4, 34.1, 43.6, 40.9, 41.6, 42.5, 38.4, 46.9],
    'Gameplay':   [39.4, 35.2, 30.1, 25.3,  9.7,  7.8, 11.3,  9.7, 10.9,  5.3,  6.0],
}
df = pd.DataFrame(data)

# ── Style ────────────────────────────────────────────────────────────────────
COLORS = {
    'Market':     '#E07B54',   # warm terracotta
    'Collecting': '#5B8DB8',   # muted blue
    'Gameplay':   '#6DBF8B',   # muted green
}

plt.rcParams.update({
    'font.family':      'Arial',
    'font.size':        11,
    'axes.spines.top':  False,
    'axes.spines.right':False,
    'axes.grid':        True,
    'grid.color':       '#E5E5E5',
    'grid.linewidth':   0.8,
    'axes.axisbelow':   True,
})

fig, ax = plt.subplots(figsize=(8, 5))

for orientation, color in COLORS.items():
    ax.plot(
        df['year'], df[orientation],
        color=color,
        linewidth=2.2,
        marker='o',
        markersize=5,
        label=orientation,
    )

# 2020 structural break annotation
ax.axvline(x=2020, color='#AAAAAA', linewidth=1, linestyle='--')
ax.text(2020.15, 57.5, '2020 boom', color='#888888', fontsize=9, va='top')

# 2026 partial year annotation
ax.axvline(x=2026, color='#CCCCCC', linewidth=1, linestyle=':')
ax.text(2025.6, 2, '*partial year', color='#AAAAAA', fontsize=8)

# Axes
ax.set_xlabel('Year', fontsize=11)
ax.set_ylabel('Share of exchange posts (%)', fontsize=11)
ax.set_title(
    'Orientation of information exchange in r/PokemonTCG, 2016\u20132026',
    fontsize=12, pad=12
)
ax.set_xticks(df['year'])
ax.set_xticklabels(df['year'], rotation=45, ha='right')
ax.yaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
ax.set_ylim(0, 65)

# Legend
ax.legend(
    title='Orientation',
    frameon=False,
    loc='upper right',
    fontsize=10,
)

fig.tight_layout()
fig.savefig('orientation_by_year.pdf', dpi=300, bbox_inches='tight')
fig.savefig('orientation_by_year.png', dpi=300, bbox_inches='tight')
print("Saved: orientation_by_year.pdf and orientation_by_year.png")
