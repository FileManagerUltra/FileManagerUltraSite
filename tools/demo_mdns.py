#!/usr/bin/env python3
"""Advertise fake SMB/SFTP hosts over mDNS for the Network screenshot.

Run with a Python that has `zeroconf` installed, and start the app with
LD_PRELOAD=/tmp/mdns_filter.so (see mdns_filter.c) so real LAN hosts stay out of the shot.
"""
import socket
import time

from zeroconf import ServiceInfo, Zeroconf

HOSTS = [
    ("demo-nas", "_smb._tcp.local.", 445, "10.20.30.10"),
    ("demo-media", "_smb._tcp.local.", 445, "10.20.30.11"),
    ("demo-studio", "_smb._tcp.local.", 445, "10.20.30.23"),
    ("demo-backup", "_sftp-ssh._tcp.local.", 22, "10.20.30.40"),
    ("demo-pi", "_sftp-ssh._tcp.local.", 22, "10.20.30.52"),
    ("demo-nas", "_sftp-ssh._tcp.local.", 22, "10.20.30.10"),
]

zc = Zeroconf()
for name, ty, port, ip in HOSTS:
    zc.register_service(ServiceInfo(
        ty, f"{name}.{ty}", port=port, addresses=[socket.inet_aton(ip)],
        server=f"{name}.local."))
print("advertising", len(HOSTS), "services", flush=True)
try:
    while True:
        time.sleep(3600)
except KeyboardInterrupt:
    zc.close()
