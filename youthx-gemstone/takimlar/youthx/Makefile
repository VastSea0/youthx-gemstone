CC ?= cc
CFLAGS ?= -O2 -Wall -Wextra -Werror -std=c11

build/camera: src/camera.c
	mkdir -p build
	$(CC) $(CFLAGS) -o $@ $<

.PHONY: camera test
camera: build/camera

build/mac_nv12.so: src/mac_nv12.c
	mkdir -p build
	$(CC) $(CFLAGS) -fPIC -shared -o $@ $<

test:
	PYTHONPATH=src python3 -m unittest discover -s tests
