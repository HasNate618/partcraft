"""Pin the Cohere vault host to its IPv4 edge.

Over IPv6 the vault answers with an empty model list and 404s every chat route, which reads as a
dead deployment rather than a routing difference.
"""
import socket

_HOST = "api.partcraft-6atuog.cloud.cohere.com"
_IP = "104.18.10.40"
_orig = socket.getaddrinfo


def _vault_ipv4_first(host, port, *args, **kwargs):
    if host == _HOST:
        return _orig(_IP, port, *args, **kwargs)
    return _orig(host, port, *args, **kwargs)


socket.getaddrinfo = _vault_ipv4_first
