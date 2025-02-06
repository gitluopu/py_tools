
import os
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).absolute().parent.parent))
from util.shell_helper import run_shell_cmd

if __name__ == "__main__":
    img = 'mogohub.tencentcloudcr.com/public/deploy-agent:v2.0.1_release-arm64'
    p = Path('/opt/sunflower/apps/deploy-agent')
    p = p / 'compose.yaml'
    run_shell_cmd(f'docker pull {img}')
    run_shell_cmd(f'docker-compose -f {p.absolute()} down')
    run_shell_cmd(f'docker-compose -f {p.absolute()} up -d')

