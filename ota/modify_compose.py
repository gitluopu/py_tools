

from pathlib import Path
import subprocess
import sys
p = Path('/tmp/deploy-agent/')
p.mkdir(parents=True,exist_ok=True)
p = p / 'compose.yaml'


fs="""
version: "3.9"
services:
  default:
    image: mogohub.tencentcloudcr.com/public/deploy-agent:v1.9.6_release-arm64
    stdin_open: true
    volumes:
      - "/var/run/docker.sock:/var/run/docker.sock"
      - "/usr/bin/docker:/usr/bin/docker"
      - "/opt/sunflower:/opt/sunflower"
      - "/data/autocar:/autocar"
      - "/data/deploy-agent:/deploy-agent"
      - "/data/deploy-agent/sdk:/passport_log"
      - "/data/nps-agent:/nps-agent"
      - "/data/ota:/ota"
      - "/data/ota/cert:/opt/sdk/src/Cert"
      - "/opt/ros/melodic/bin:/ros"
    network_mode: host
    restart: always
    privileged: true
    runtime: nvidia
    command:
      - "run"
    environment:
      SUNFLOWER_HOME: '/opt/sunflower'
      AUTOPILOT_STATE: '/autocar/autopilot_state/autopilot_state'
      SYSTEM_HOST: '/autocar/autopilot_state/system_master_host'
      VEHICLE_MONITOR: '/autocar/vehicle_monitor'
"""

def run_cmd(cmd:str):
    print(f'run_cmd {cmd}')
    subprocess.run(cmd,shell=True)



def upload(ip:str):
    run_cmd(f'sshpass -p MOGO#zhidao10 scp a.py titan@{ip}:/tmp')

def run(ip:str):
    run_cmd(f"sshpass -p MOGO#zhidao10 ssh -o StrictHostKeyChecking=no titan@{ip} 'python3 /tmp/a.py abc'")

def transf():
    ips = ['192.168.1.'+str(102+i) for i in range(6)]
    for ip in ips:
        print(f'upload {ip}')
        upload(ip)
        run(ip)
def do_job():
    p.write_text(fs)
    try:
        run_cmd(f'docker-compose -f {p.absolute()} down')
    except Exception as e:
        print(e)
    try:
        run_cmd(f'docker-compose -f {p.absolute()} up -d')
    except Exception as e:
        print(e)
    run_cmd(f'docker cp {p.absolute()} deploy-agent-default-1:/tmp')
    run_cmd(f"docker exec deploy-agent-default-1 bash -c 'cat /tmp/compose.yaml > /opt/sunflower/apps/deploy-agent/compose.yaml'")
    
if __name__ == "__main__":
    if len(sys.argv) == 1:
        transf()
    else:
        do_job()
        

        
