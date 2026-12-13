
import getpass
import paramiko

username = input("iLab username: ")
password = getpass.getpass("iLab password: ")

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())

try:
    ssh.connect(
        hostname="ilab.cs.rutgers.edu",
        username=username,
        password=password,
        timeout=10
    )

    stdin, stdout, stderr = ssh.exec_command("hostname")
    print("Connected successfully!")
    print(stdout.read().decode())

finally:
    ssh.close()
