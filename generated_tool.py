```python
import os
import socket
from ipaddress import IPv4Network

def scan_port(hostname, port):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    result = sock.connect_ex((hostname, port))
    if result == 0:
        return True
    else:
        return False
        
def scan_network():
    network = IPv4Network('192.168.1.0/24')
    active_hosts = []
    
    for host in network.hosts():
        if os.system("ping -c 1 " + str(host)) == 0:
            active_hosts.append(str(host))
            
    return active_hosts

def check_port_on_active_hosts():
    active_hosts = scan_network()
    
    for host in active_hosts:
        if scan_port(host, 22):
            print(f"Host {host} has port 22 open")

check_port_on_active_hosts()
```
