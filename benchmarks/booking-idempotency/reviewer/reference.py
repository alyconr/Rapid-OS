class Ledger:
    def __init__(self):
        self.sent = []
        self._seen = set()

    def process(self, tenant: str, booking: str, event: str, status: str) -> bool:
        key = tenant, booking
        if status != "approved" or key in self._seen:
            return False
        self._seen.add(key)
        self.sent.append(key)
        return True
