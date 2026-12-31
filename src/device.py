"""Synchronous transport for the 32-key Stream Deck XL (2022)."""

from functools import lru_cache
from io import BytesIO

import hid
from PIL import Image
from StreamDeck.Devices.StreamDeck import ControlType
from StreamDeck.Devices.StreamDeckXL import StreamDeckXL


@lru_cache(maxsize=96)
def _jpeg(rgb: bytes) -> bytes:
    # The XL mounts its keys upside down. Optimized tables save USB reports.
    image = Image.frombytes("RGB", (96, 96), rgb).transpose(Image.Transpose.ROTATE_180)
    with BytesIO() as buf:
        image.save(buf, "JPEG", quality=80, subsampling=1, optimize=True)
        return buf.getvalue()


class _Transport:
    """Adapt hidapi to the XL driver's synchronous report methods."""

    def __init__(self):
        self.handle = hid.device()
        self.handle.open(0x0FD9, 0x008F)

    @property
    def usb(self):
        if self.handle is None:
            raise OSError("Stream Deck is gesloten")
        return self.handle

    def read(self, length):
        report = self.usb.read(length, 4)
        if not report:
            return None
        if len(report) != length:
            raise OSError("Onvolledig toetsenrapport van Stream Deck")
        return report

    def read_feature(self, number, length):
        return self.usb.get_feature_report(number, length)

    def write(self, data):
        if self.usb.write(bytes(data)) != len(data):
            raise OSError("Onvolledige beeldoverdracht naar Stream Deck")

    def write_feature(self, data):
        # StreamDeck 0.10 produces one surplus padding byte for brightness.
        if self.usb.send_feature_report(bytes(data[:32])) != 32:
            raise OSError("Stream Deck heeft de instelling niet ontvangen")

    def close(self):
        handle, self.handle = self.handle, None
        if handle is not None:
            handle.close()


class Device:
    """One event loop owns this device. Key 0 is at the top left."""

    def __init__(self):
        self._transport = _Transport()
        # Calling the driver's open() would start a competing reader thread.
        self._deck = StreamDeckXL(self._transport)
        self._displayed = [None] * self._deck.KEY_COUNT
        self._reset_stream = True

    def firmware(self) -> str:
        return self._deck.get_firmware_version()

    def read(self) -> set[int] | None:
        """A timeout returns None. Releasing the last key returns an empty set."""
        state = self._deck._read_control_states()
        if state is None:
            return None
        return {i for i, pressed in enumerate(state[ControlType.KEY]) if pressed}

    def draw(self, i: int, image: Image.Image) -> None:
        if self._transport.handle is None:
            raise OSError("Stream Deck is gesloten")
        if not 0 <= i < self._deck.KEY_COUNT:
            raise IndexError(i)
        if image.mode != "RGB" or image.size != (96, 96):
            raise ValueError("Verwacht een RGB-afbeelding van 96 bij 96 pixels")
        data = _jpeg(image.tobytes())
        if self._displayed[i] == data:
            return
        if self._reset_stream:
            self._deck._reset_key_stream()
        # If any page fails, retry from a clean stream on the next draw.
        self._reset_stream = True
        self._displayed[i] = None
        self._deck.set_key_image(i, data)
        self._displayed[i] = data
        self._reset_stream = False

    def brightness(self, percent: int) -> None:
        self._deck.set_brightness(round(percent))

    def close(self) -> None:
        if self._transport.handle is None:
            return
        try:
            self._deck.reset()
        except OSError:
            pass  # The device may already be unplugged.
        finally:
            self._transport.close()
