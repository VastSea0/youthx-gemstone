import os
from pathlib import Path
import socket
import subprocess
import tempfile
import threading
import unittest
from unittest.mock import Mock

import numpy as np

from youthx.mac_camera import FRAME_BYTES, converter, stream_frames

ROOT = Path(__file__).resolve().parents[1]


class MacFrames(unittest.TestCase):
    def test_center_crop_color_and_dimensions(self):
        with tempfile.TemporaryDirectory() as tmp:
            lib = Path(tmp)/"nv12.so"
            subprocess.run(["cc", "-O2", "-fPIC", "-shared", str(ROOT/"src/mac_nv12.c"), "-o", str(lib)], check=True)
            decode = converter(lib)
            packet = bytearray(FRAME_BYTES)
            data = np.frombuffer(packet, dtype=np.uint8).reshape(-1, 640)
            data[:480] = 16
            data[60:420] = 235
            data[480:] = 128
            result = decode(packet)
            self.assertEqual(result.shape, (180, 320, 3))
            self.assertTrue((result == 255).all())
            data[60:62,:2] = 81
            data[480+30,:2] = [90,240]
            np.testing.assert_allclose(decode(packet)[0,0], [255,0,0], atol=1)
            with self.assertRaises(ValueError):
                decode(packet[:-1])

    def test_partial_packet_is_never_a_frame(self):
        station = Mock(max_age=2)
        board, mac = socket.socketpair()
        with board, mac:
            mac.sendall(b"short")
            mac.shutdown(socket.SHUT_WR)
            with self.assertRaises(EOFError):
                stream_frames(station, threading.Event(), bytes, board.fileno(), board.fileno())
            station.receive.assert_not_called()

    def test_credit_and_full_frame(self):
        board, mac = socket.socketpair()
        closing = threading.Event()
        station = Mock(max_age=2)
        station.receive.side_effect = lambda *args: closing.set()
        with board, mac:
            mac.settimeout(2)
            thread = threading.Thread(target=stream_frames, args=(station, closing, bytes, board.fileno(), board.fileno()))
            thread.start()
            try:
                self.assertEqual(mac.recv(1), b"F")
                payload = os.urandom(FRAME_BYTES)
                mac.sendall(payload[:7])
                mac.sendall(payload[7:])
                self.assertEqual(mac.recv(1), b"F")
                thread.join(2)
                self.assertFalse(thread.is_alive())
                station.receive.assert_called_once()
                self.assertEqual(station.receive.call_args.args[0], payload)
            finally:
                closing.set()
                thread.join(2)
