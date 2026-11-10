"""The four-timestamp exchange and the estimates derived from it.

A client sends a request at true time ``t1`` and records its own clock reading
as ``T1``; the server records ``T2`` when the request arrives and ``T3`` when it
sends the reply; the client records ``T4`` when the reply arrives. Writing
``d_fwd`` for the forward delay, ``p`` for the server's processing time and
``d_rev`` for the reverse delay:

    t2 = t1 + d_fwd
    t3 = t2 + p
    t4 = t3 + d_rev

From the four readings the client estimates

    delay  = (T4 - T1) - (T3 - T2)
    offset = ((T2 - T1) + (T3 - T4)) / 2

``delay`` is the round trip with the server's own processing time removed, and
``offset`` is how far the *client* is behind the server: a positive offset means
the client must be moved forward. This is Cristian's algorithm written in the
form NTP uses, which is what makes the server processing time cancel out of the
offset instead of biasing it.

The estimate is exact only if the two directions take the same time. With
``d_fwd != d_rev`` the error that survives the correction is
``(d_fwd - d_rev) / 2``, and no client can detect it from the timestamps alone;
the simulator knows the true delays and reports this residual instead of hiding
it.
"""

from __future__ import annotations

from dataclasses import dataclass

from .clock import PhysicalClock
from .network import PathDelays
from .server import TimeServer


@dataclass(frozen=True)
class ExchangeResult:
    """One synchronization exchange, as seen by the client and as it truly was."""

    t1: float
    t2: float
    t3: float
    t4: float
    delay: float
    offset: float
    true_offset: float
    residual: float

    @property
    def server_processing_time(self) -> float:
        """The ``T3 - T2`` term removed from the round trip."""
        return self.t3 - self.t2


def exchange(
    client: PhysicalClock,
    server: TimeServer,
    path: PathDelays,
    send_time: float,
) -> ExchangeResult:
    """Run one request/reply exchange starting at ``send_time`` (true seconds).

    ``true_offset`` and ``residual`` need information a real client does not
    have: the ground-truth delays. They are carried here so the simulator can
    show what the estimate could not know.
    """
    t1 = client.reading(send_time)
    t2 = server.reading(send_time + path.forward)
    t3 = server.reading(send_time + path.forward + path.processing)
    t4 = client.reading(send_time + path.round_trip)

    delay = (t4 - t1) - (t3 - t2)
    offset = ((t2 - t1) + (t3 - t4)) / 2

    # What the client should have added, measured at the instant its reply
    # arrived: server reading minus client reading at that same true time. The
    # clock's drift during the exchange is a microsecond-scale second-order
    # term and is included here by evaluating both readings at that instant.
    reply_arrival = send_time + path.round_trip
    true_offset = server.reading(reply_arrival) - client.reading(reply_arrival)

    return ExchangeResult(
        t1=t1,
        t2=t2,
        t3=t3,
        t4=t4,
        delay=delay,
        offset=offset,
        true_offset=true_offset,
        residual=offset - true_offset,
    )
