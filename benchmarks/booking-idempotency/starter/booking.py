class Ledger:
    def __init__(self):
        self.sent = []

    def process(self, tenant: str, booking: str, event: str, status: str) -> bool:
        if status != "approved":
            return False
        self.sent.append((tenant, booking))
        return True
