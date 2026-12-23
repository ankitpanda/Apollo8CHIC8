"""Apollo 8 return geometry, 1968-12-27. Distances in km, time in seconds.

An inertial frame aligned to Earth at the reference epoch is used for
integration. The position is then rotated to terrestrial axes at the trial
time. No observed image feature or test-site coordinate enters this module.
"""
import math
from datetime import datetime
from functools import lru_cache

import numpy as np

R = 6378.137
E2 = 0.00669437999
MU = 398600.44
OMEGA = 2 * math.pi / 86164.0905
T0 = datetime(1968, 12, 27, 7, 30)
DAYS = (T0 - datetime(2000, 1, 1, 12)).total_seconds() / 86400
ENTRY = (datetime(1968, 12, 27, 15, 37, 12, 800000) - T0).total_seconds()
# Apollo 8 Mission Report, Table 6.9-IV, BET. Feet, feet per second.
BET = np.array([-16793369, 10749608, 7539719, -18912.9, -24299.8, -19072.9])


def rz(angle):
    c, s = math.cos(angle), math.sin(angle)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def unit(p):
    return p / np.linalg.norm(p)


def sidereal(dt):
    return math.radians((280.46061837 + 360.98564736629 * (DAYS + dt / 86400)) % 360)


def sun(dt):
    """Low precision geocentric direction of the Sun, in rotating axes."""
    n = DAYS + dt / 86400
    g = math.radians(357.528 + 0.9856003 * n)
    lon = math.radians(280.460 + 0.9856474 * n + 1.915 * math.sin(g)
                       + 0.020 * math.sin(2 * g))
    tilt = math.radians(23.439 - 0.0000004 * n)
    return rz(-sidereal(dt)) @ np.array([
        math.cos(lon), math.cos(tilt)*math.sin(lon), math.sin(tilt)*math.sin(lon)
    ])


def earth_point(lat, lon, h=0):
    """Geodetic degrees, east positive. Scalars or same-length vectors."""
    lat, lon = np.deg2rad(lat), np.deg2rad(lon)
    n = R / np.sqrt(1 - E2*np.sin(lat)**2)
    return np.array([(n+h)*np.cos(lat)*np.cos(lon),
                     (n+h)*np.cos(lat)*np.sin(lon),
                     (n*(1-E2)+h)*np.sin(lat)])


SUN0 = sun(0) * 147100000


def derivative(state, dt, tides=True, j2=True):
    pos = state[:3]
    r = np.linalg.norm(pos)
    acc = -MU * pos / r**3
    if j2:
        acc *= 1 + 1.5 * 0.00108263 * (R/r)**2 * (np.array([1, 1, 3]) - 5*(pos[2]/r)**2)
    if tides:
        # Approximate directions and ranges only. Check with tides disabled.
        lat, lon = np.deg2rad([2 + 5*dt/86400, 155 + 13*dt/86400])
        moon = 380000*np.array([math.cos(lat)*math.cos(lon),
                                math.cos(lat)*math.sin(lon), math.sin(lat)])
        for gm, body in [(4902.8, moon), (132712440018, SUN0)]:
            delta = body - pos
            acc += gm*(delta/np.linalg.norm(delta)**3 - body/np.linalg.norm(body)**3)
    return np.concatenate((state[3:], acc))


@lru_cache(maxsize=256)
def position(dt, step=60, tides=True, j2=True, original_tides=False):
    """Runge-Kutta back-propagation to dt seconds relative to T0."""
    if dt > ENTRY or step <= 0:
        raise ValueError("Require positive step and a time no later than entry")
    # The article run left the approximate external-body directions in
    # the entry-aligned integration frame. Retain that convention only
    # to reproduce it. The default uses the epoch of the direction estimates.
    offset = OMEGA*ENTRY if original_tides else 0.
    rot = rz(OMEGA*ENTRY - offset - sidereal(ENTRY))
    state = np.concatenate((rot @ BET[:3], rot @ BET[3:])) * 0.0003048
    t = ENTRY
    while t > dt:
        h = max(-step, dt - t)
        k1 = derivative(state, t, tides, j2)
        k2 = derivative(state + h*k1/2, t+h/2, tides, j2)
        k3 = derivative(state + h*k2/2, t+h/2, tides, j2)
        k4 = derivative(state + h*k3, t+h, tides, j2)
        state += (h/6)*(k1 + 2*k2 + 2*k3 + k4)
        t += h
    return rz(offset - OMEGA*dt) @ state[:3]


def interpolator(**kwargs):
    """Local surrogate for the repeated trial projections. Never extrapolate."""
    times = np.arange(-480., 481., 120.)
    coefficients = np.polynomial.polynomial.polyfit(
        times/60, np.array([position(t, **kwargs) for t in times]), 5)

    def evaluate(dt):
        if abs(dt) > 480:
            return position(float(dt), **kwargs)
        return np.polynomial.polynomial.polyval(dt/60, coefficients)

    return evaluate
