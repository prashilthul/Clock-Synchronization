"""Physical clock synchronization simulator.

Models a small cluster of nodes whose clocks each start at a different time and
run at a slightly different rate, and synchronizes them against a reference time
server using the four-timestamp exchange behind Cristian's algorithm.
"""

__version__ = "0.1.0"
