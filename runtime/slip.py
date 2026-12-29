"""Compare torque-free ascent with rigid drift on identical profiles."""
from .shear import compare_winds


def slip(app, folder, tmp):
    # Compare at similar angular offsets. The smaller world reaches
    # one degree of separation about ten times sooner than the giant.
    return compare_winds(app, folder, tmp, [(None, 70*86400, 3600), (None, 7*86400, 480)])
