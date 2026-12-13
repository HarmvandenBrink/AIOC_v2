"""CM108-style GPIO control of the AIOC over hidraw (PTT and radio power)."""
import glob
import os
import threading

# CM108 GPIO bits as used by the AIOC firmware defaults:
#   GPIO3 -> OUT1 = PTT        GPIO4 -> OUT2 = radio power switch (optional, not part of the AIOC)
GPIO3 = 0x04
GPIO4 = 0x08
KNOWN_IDS = ("00001209:00007388", "00000D8C:0000000C", "00000D8C:0000013A", "00000D8C:00000012")


def find_hidraw():
    """Return the hidraw device node of the AIOC, or None."""
    for path in sorted(glob.glob("/sys/class/hidraw/hidraw*")):
        try:
            with open(os.path.join(path, "device", "uevent")) as fh:
                uevent = fh.read().upper()
        except OSError:
            continue
        if any(i in uevent for i in KNOWN_IDS):
            return "/dev/" + os.path.basename(path)
    return None


class AiocGpio:
    """Keeps the GPIO state byte and writes it as a CM108 HID output report.

    Report layout (after the report-id byte): HID_OR0=0, HID_OR1=GPIO data, HID_OR2=GPIO direction mask, HID_OR3=0.
    PTT and power share one byte, so every write carries both.
    """

    def __init__(self, device=None, ptt_mask=GPIO3, power_mask=GPIO4):
        self.device = device
        self.ptt_mask = ptt_mask
        self.power_mask = power_mask
        self.state = 0
        self._lock = threading.Lock()

    def _write(self):
        dev = self.device or find_hidraw()
        if dev is None:
            raise OSError("AIOC hidraw device not found")
        mask = self.ptt_mask | self.power_mask
        report = bytes([0x00, 0x00, self.state & 0x0F, mask & 0x0F, 0x00])
        fd = os.open(dev, os.O_WRONLY)
        try:
            os.write(fd, report)
        finally:
            os.close(fd)

    def _set(self, mask, on):
        with self._lock:
            self.state = (self.state | mask) if on else (self.state & ~mask)
            self._write()

    def ptt(self, on):
        self._set(self.ptt_mask, on)

    def power(self, on):
        if not on:  # never leave PTT asserted on a radio that is being switched off
            with self._lock:
                self.state &= ~self.ptt_mask
        self._set(self.power_mask, on)

    @property
    def ptt_on(self):
        return bool(self.state & self.ptt_mask)

    @property
    def power_on(self):
        return bool(self.state & self.power_mask)
