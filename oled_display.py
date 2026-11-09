"""SSD1306 framebuffer writes in small I2C transactions."""
import adafruit_ssd1306


class OLED(adafruit_ssd1306.SSD1306_I2C):
    def write_framebuf(self):
        # Each transaction needs its own 0x40 data prefix. Horizontal addressing
        # keeps the display cursor advancing across successive transactions.
        data = memoryview(self.buffer)[1:]
        with self.i2c_device:
            for start in range(0, len(data), 32):
                self.i2c_device.write(b"\x40" + bytes(data[start:start + 32]))
