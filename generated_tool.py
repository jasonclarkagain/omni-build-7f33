import socket
import subprocess
from ipaddress import IPv4Network
import nmap

def scan_smb(hostname):
    port = 445
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    result = sock.connect_ex((hostname, port))
    if result == 0:
        os.system(f"smbclient -L {hostname} -U %")
        return True
    else:
        return False

def scan_network():
    network = IPv4Network('10.0.0.0/24')
    active_hosts = []
    
    for host in network.hosts():
        if subprocess.call("ping -c 1 " + str(host), shell=True) == 0:
            active_hosts.append(str(host))
            
    return active_hosts

def check_smb_on_active_hosts():
    active_hosts = scan_network()
    
    for host in active_hosts:
        if scan_smb(host):
            print(f"Host {host} has SMB service open")

if __name__ == "__main__":
    check_smb_on_active_hosts()