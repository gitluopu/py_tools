
import os
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).absolute().parent.parent))
from util.shell_helper import run_shell_cmd
def make_compose(img:str,is_use_test_server:bool)->str:
    return f"""
# Field:time: 1719621969720
# Field:time_str: 2024-06-29 08:46:09
# Field:release_id: 14558

version: "3.9"
services:
  default:
    image: {img}
    container_name: deploy-agent_default_1
    entrypoint: "tail -f /dev/null"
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
    environment:
      SUNFLOWER_HOME: '/opt/sunflower'
      AUTOPILOT_STATE: '/autocar/autopilot_state/autopilot_state'
      SYSTEM_HOST: '/autocar/autopilot_state/system_master_host'
      VEHICLE_MONITOR: '/autocar/vehicle_monitor'
      IS_USE_TEST_SERVER: '{is_use_test_server}'
"""

if __name__ == "__main__":
    img = 'mogohub.tencentcloudcr.com/public/deploy-agent:v2.0.1_release-arm64'
    s = make_compose(img,False)
    p = Path('/tmp/deploy-agent')
    p.mkdir(exist_ok=True)
    p = p / 'compose.yaml'
    p.write_text(s)
    run_shell_cmd(f'docker pull {img}')
    run_shell_cmd(f'docker-compose -f {p.absolute()} down')
    run_shell_cmd(f'docker-compose -f {p.absolute()} up -d')

