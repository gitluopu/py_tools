
import subprocess
import os
import sys
def run_shell_cmd(cmd:str):
    print(cmd)
    process = subprocess.Popen(cmd, shell=True, stdout=sys.stdout, stderr=sys.stderr)
    process.communicate()
    if process.returncode!=0:
        raise Exception(f'{cmd}:exception')
if __name__ == '__main__':
    if len(sys.argv) == 1:
        run_shell_cmd(f'docker exec deploy-agent_default_1 python3 /opt/sdk/tools/docker/remote_upgrade.py')
    else:
        run_shell_cmd(f'docker exec deploy-agent_default_1 python3 /opt/sdk/tools/docker/remote_upgrade.py run')
 


