
 docker exec deploy-agent_default_1 python3 /opt/sdk/tools/docker/remote_upgrade.py



  docker-compose -f /opt/sunflower/apps/deploy-agent/compose.yaml down && docker-compose -f /opt/sunflower/apps/deploy-agent/compose.yaml up -d