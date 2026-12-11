"""Single-slot fixture. The two timer implementations differ only on cancellation."""


class Timer:
    def __init__(self, drain_on_cancel):
        self.drain_on_cancel = drain_on_cancel
        self.pending = None

    def cancel(self):
        if self.drain_on_cancel:
            self.pending = None

    def run_pending(self):
        if self.pending:
            callback, self.pending = self.pending, None
            callback()


class Reservation:
    def __init__(self, timer):
        self.timer = timer
        self.owner = "A"

    def queue_a_timeout(self):
        assert self.owner == "A"
        self.timer.pending = self.expire_slot

    def expire_slot(self):
        self.owner = "free"

    def release_a(self):
        assert self.owner == "A"
        self.timer.cancel()
        self.owner = "free"

    def grant_b(self):
        assert self.owner == "free"
        self.owner = "B"

    def lookup(self):
        return self.owner


if __name__ == "__main__":
    import argparse
    import json

    parser = argparse.ArgumentParser()
    parser.add_argument("--drain", action="store_true")
    timer = Timer(parser.parse_args().drain)
    reservation = Reservation(timer)
    owners = [reservation.owner]
    for operation in (reservation.queue_a_timeout, reservation.release_a, reservation.grant_b, timer.run_pending):
        operation()
        owners.append(reservation.owner)
    owners.append(reservation.lookup())
    print(json.dumps(owners))
