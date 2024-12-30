from base64 import b64decode
from base64 import b64encode
config = """
# Field:time: 1719621969720
# Field:time_str: 2024-06-29 08:46:09
# Field:release_id: 14558

version: "3.9"
services:
  default:
    image: mogohub.tencentcloudcr.com/public/deploy-agent:v1.9.0_release-arm64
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

c1 = b64encode(config.encode())
c = b64decode(c1).decode()
# print(c)
print(c1)