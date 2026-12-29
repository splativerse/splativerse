"""Compare a moving envelope to two displaced copies at the same clock times."""
from .shear import WINDS, compare_winds


def flow(app, folder, tmp):
    return compare_winds(app, folder, tmp, WINDS, coupled=True)
