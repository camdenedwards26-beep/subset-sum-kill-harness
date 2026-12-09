"""Shared matplotlib style (reference palette: thin marks, recessive grid, fixed hue order)."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

SERIES = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17', '#6a4ce2', '#ec4647']
TEXT, TEXT2, GRID = '#191919', '#666666', '#e5e5e5'


def setup():
    plt.rcParams.update({
        'font.size': 10, 'axes.edgecolor': GRID, 'axes.labelcolor': TEXT, 'text.color': TEXT,
        'xtick.color': TEXT2, 'ytick.color': TEXT2, 'axes.grid': True, 'grid.color': GRID,
        'grid.linewidth': 0.8, 'axes.spines.top': False, 'axes.spines.right': False,
        'lines.linewidth': 2, 'lines.markersize': 6, 'legend.frameon': False, 'figure.dpi': 100,
        'savefig.dpi': 200, 'savefig.bbox': 'tight'})
    return plt
