"""Uncompressed camera input via SSH. All pixel operations run on Gemstone."""
import ctypes
import os
import select
import time

import numpy as np

from youthx.camera import PREVIEW_WIDTH, PREVIEW_HEIGHT
from youthx.operator import TEAM

FRAME_BYTES = 640 * 480 * 3 // 2


def converter(path):
    convert = ctypes.CDLL(str(path)).mac_nv12_rgb
    convert.restype = None
    convert.argtypes = [ctypes.c_void_p, ctypes.c_void_p]

    def decode(packet):
        if len(packet) != FRAME_BYTES:
            raise ValueError("Eksik NV12 karesi")
        rgb = np.empty((PREVIEW_HEIGHT, PREVIEW_WIDTH, 3), np.uint8)
        convert(ctypes.addressof(ctypes.c_uint8.from_buffer(packet)), rgb.ctypes.data)
        return rgb
    return decode


def stream_frames(station, closing, decode, input_fd=0, request_fd=3):
    # Request time on the board is a conservative timestamp. A delayed reply
    # cannot be used as a fresh frame, even if the Mac and O1 clocks differ.
    packet = bytearray(FRAME_BYTES)
    view = memoryview(packet)
    number = 0
    requested = time.monotonic()
    os.write(request_fd, b"F")
    while not closing.is_set():
        offset = 0
        timed_out = False
        while offset < FRAME_BYTES:
            if closing.is_set():
                return
            if not select.select([input_fd], [], [], .1)[0]:
                if not timed_out and time.monotonic()-requested > station.max_age:
                    station.camera_failed("MacBook kamera akışı bekleniyor")
                    timed_out = True
                continue
            n = os.readv(input_fd, [view[offset:]])
            if not n:
                raise EOFError("MacBook kamera bağlantısı kesildi")
            offset += n
        captured, requested = requested, time.monotonic()
        os.write(request_fd, b"F")
        if requested - captured > station.max_age:
            station.camera_failed("Geciken MacBook karesi atlandı")
            continue
        number += 1
        station.receive(decode(packet), captured, number)


def mac_loop(args, station, closing):
    try:
        decode = converter(TEAM / "build/mac_nv12.so")
        print("MacBook USB-C | 640x480 NV12 | Gemstone RGB 320x180", flush=True)
        stream_frames(station, closing, decode)
    except (OSError, EOFError, ValueError, RuntimeError) as exc:
        station.camera_failed(str(exc))
        print(f"MacBook kamera durdu | {exc}", flush=True)
        if not station.snapshot()["reason"]:
            from gi.repository import GLib, Gtk
            GLib.idle_add(Gtk.main_quit)
