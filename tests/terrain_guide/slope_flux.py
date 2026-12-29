"""Closed, square finite volumes. Fixed bed and bulk density. No calibrated time."""
from dataclasses import dataclass

import numpy as np


def field(value, shape):
    a = np.broadcast_to(np.asarray(value, dtype=float), shape)
    if not np.isfinite(a).all() or (a < 0).any():
        raise ValueError("Expected finite nonnegative material data")
    return a


def derivative(z, dry, axis, pitch):
    """Centred over supported neighbours, one-sided at walls, zero if isolated."""
    a, b = edges(axis)
    connected = dry[a] & dry[b]
    difference = np.where(connected, (z[b] - z[a]) / pitch, 0.)
    total = np.zeros_like(z)
    count = np.zeros_like(z)
    for index in (a, b):
        total[index] += difference
        count[index] += connected
    return total / np.maximum(count, 1)


def edges(axis):
    return ((np.s_[:-1, :], np.s_[1:, :]) if axis == 0
            else (np.s_[:, :-1], np.s_[:, 1:]))


@dataclass
class Layer:
    bed: np.ndarray         # fixed vertical elevation in m
    dry: np.ndarray         # in-domain centres, impermeable walls elsewhere
    density: np.ndarray     # kg/m³ for the local column, including received mass
    friction: np.ndarray
    cohesion: np.ndarray    # Pa, held fixed, even as mass changes
    pitch: float            # projected square side in m
    gravity: float          # m/s²

    @classmethod
    def start(cls, z, dry, sigma, density, friction, cohesion, pitch, gravity):
        """Initial top elevations and stated kg per m² of local slope."""
        z = np.asarray(z, dtype=float)
        dry = np.asarray(dry)
        if (z.ndim != 2 or not np.isfinite(z).all() or dry.shape != z.shape
                or dry.dtype != bool or not dry.any()):
            raise ValueError("Expected finite elevations and a nonempty boolean domain")
        if not (0 < pitch < np.inf and 0 < gravity < np.inf):
            raise ValueError("Expected positive finite pitch and gravity")
        sigma, density, friction, cohesion = (
            field(value, z.shape) for value in (sigma, density, friction, cohesion))
        if (density <= 0).any():
            raise ValueError("Positive density required for receiving columns")
        layer = cls(z, dry.copy(), density.copy(), friction.copy(), cohesion.copy(), pitch, gravity)
        area, _ = layer.geometry(z)
        mass = np.where(dry, sigma * area, 0.)
        # Volume = vertical thickness × projected area = normal depth × slope area.
        layer.bed = z - layer.vertical(mass)
        return layer, mass

    def geometry(self, z):
        grad = [derivative(z, self.dry, axis, self.pitch) for axis in range(2)]
        area = self.pitch**2 * np.hypot(1., np.hypot(*grad))
        return area, grad

    def vertical(self, mass):
        return mass / (self.density * self.pitch**2)

    def step(self, mass, rate, *, fractional=False):
        """Advance once. Return mass and signed transfers in kg toward +row, +column."""
        mass = field(mass, self.dry.shape)
        if mass[~self.dry].any() or not (0 < rate < np.inf):
            raise ValueError("Unexpected mass outside domain or invalid numerical rate")
        if fractional and rate > .25:
            raise ValueError("A fractional pass may spend at most a quarter per face")
        z = self.bed + self.vertical(mass)
        area, gradient = self.geometry(z)
        resistance_g = np.divide(self.cohesion * area, mass * self.gravity,
                                 out=np.full_like(mass, np.inf), where=mass > 0)
        requested = np.zeros_like(mass)
        faces = []
        for axis in range(2):
            a, b = edges(axis)
            # Estimate the two components on the same face. Use the sign of
            # the actual height drop to select exactly one uphill donor.
            drop = (z[a] - z[b]) / self.pitch
            transverse = (gradient[1-axis][a] + gradient[1-axis][b]) * .5
            grade = np.hypot(drop, transverse)

            def donor(values):
                return np.where(drop > 0, values[a], values[b])

            excess = (grade - donor(self.friction)) / np.hypot(1., grade) - donor(resistance_g)
            direction = np.divide(drop, grade, out=np.zeros_like(drop), where=grade > 0)
            # A fixed reference volume can ask for the full supply at low
            # stock. Compare spending a fraction of the actual donor instead.
            scale = donor(mass) if fractional else self.pitch**3 * donor(self.density)
            kg = rate * scale * np.maximum(excess, 0.) * direction
            kg = np.where(self.dry[a] & self.dry[b], kg, 0.)
            requested[a] += np.maximum(kg, 0.)
            requested[b] += np.maximum(-kg, 0.)
            faces.append(kg)
        # All faces share one pre-step donor budget. No incoming material
        # can fund a second transfer in this pass.
        if fractional:
            assert np.all(requested <= mass)
        spent = np.minimum(requested, mass)
        factor = np.divide(spent, requested, out=np.zeros_like(mass), where=requested > 0)
        remaining = mass - spent
        for axis, kg in enumerate(faces):
            a, b = edges(axis)
            kg *= np.where(kg > 0, factor[a], factor[b])
            remaining[a] += np.maximum(-kg, 0.)
            remaining[b] += np.maximum(kg, 0.)
        if not np.isfinite(remaining).all():
            raise ArithmeticError("Non-finite mass")
        return remaining, faces
