from base64 import b64decode
from base64 import b64encode
import subprocess
import sys
import os


def make_compose(img:str,is_use_test_server:bool)->str:
    return f"""
# Field:time: 1719621969720
# Field:time_str: 2024-06-29 08:46:09
# Field:release_id: 14558

version: "3.9"
services:
  default:
    image: {img}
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
      IS_USE_TEST_SERVER: '{is_use_test_server}'
"""
def run_shell_cmd(cmd:str):
    print(cmd)
    process = subprocess.Popen(cmd, shell=True, stdout=sys.stdout, stderr=sys.stderr)
    process.communicate()
    if process.returncode!=0:
        raise Exception(f'{cmd}:exception')
    
def create_base(config:str)->None:
    c = b64encode(config.encode()).decode()
    cmd_img = f'mogohub.tencentcloudcr.com/public/deploy-agent:v2.0.1_release-arm64'
    run_shell_cmd(f'docker pull {cmd_img}')
    run_shell_cmd(f'docker run --rm -i '
     f'-v /opt/sunflower:/opt/sunflower '
     f'-v /var/run/docker.sock:/var/run/docker.sock '
     f'{cmd_img} lpcmd-upgrade-self '
     f'--config={c} '
     )

def create_test():
    img = f'mogohub.tencentcloudcr.com/public/deploy-agent:v2.0.1_release-arm64'
    create_base(make_compose(img,True))
    

def create_normal():
    img = f'mogohub.tencentcloudcr.com/public/deploy-agent:v2.0.1_release-arm64'
    create_base(make_compose(img,False))
    
if __name__ == "__main__":
    create_test()
