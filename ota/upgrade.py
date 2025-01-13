import os
import sys
from pathlib import Path
p = str(Path(__file__).parent)
print(p)
sys.path.append(p)

from util.shell_helper import run_shell_cmd

if __name__ == '__main__':
    if len(sys.argv) == 1:
        run_shell_cmd(f'docker exec deploy-agent_default_1 python3 /opt/sdk/tools/docker/remote_upgrade.py')
    else:
        run_shell_cmd(f'docker exec deploy-agent_default_1 python3 /opt/sdk/tools/docker/remote_upgrade.py run')
 


