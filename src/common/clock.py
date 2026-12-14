import threading

class LamportClock:
    def __init__(self, value=0):
        self.value = value
        self.lock = threading.Lock()

    def tick(self, remote=0):
        with self.lock:
            self.value = max(self.value, int(remote)) + 1
            return self.value
