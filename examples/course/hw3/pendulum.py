"""PHY homework 3: simple pendulum with a velocity-Verlet integrator."""
import math


def verlet_step(theta, omega, dt, g=9.81, length=1.0):
    a = -(g / length) * math.sin(theta)
    theta_new = theta + omega * dt + 0.5 * a * dt * dt
    a_new = -(g / length) * math.sin(theta_new)
    return theta_new, omega + 0.5 * (a + a_new) * dt
