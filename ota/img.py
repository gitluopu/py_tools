import subprocess
import sys
import sqlite3
import os
import docker
def run_shell_cmd(cmd:str):
    print(cmd)
    process = subprocess.Popen(cmd, shell=True, stdout=sys.stdout, stderr=sys.stderr)
    process.communicate()
    if process.returncode!=0:
        raise Exception(f'{cmd}:exception')

class LpTyper:
    def __init__(self):
        self.__funcs = {}
        self.__funcs['print_all'] = lambda : self.print()
    def add(self,func):
        name = func.__name__
        if name in self.__funcs:
            print(f'LpTyper::add [{name}] alread exists')
            return func
        self.__funcs[func.__name__] = func
        return func
    def print(self):
        [print(key) for key in self.__funcs.keys()]
        # print(self.__funcs.keys())
    def exec(self,name:str,*args,**kwargs):
        f = self.__funcs.get(name)
        if f is not None:
            f(*args,**kwargs)
        else:
            print(f'LpTyper::exec [{name}] is not exists')


class Compose:
    def __init__(self):
        self.compose_dir = '/tmp/deploy-agent'
        os.makedirs(self.compose_dir, exist_ok=True)
        self.file = os.path.join(self.compose_dir, 'compose.yaml')
    def create(self,img):
        run_shell_cmd(f'docker pull {img}')
        self.write(img)
        run_shell_cmd(f'cd {self.compose_dir} && docker-compose -f compose.yaml up -d')
    def write(self,img):
        content = f"""
            # Field:time: 1718879865243
            # Field:time_str: 2024-06-20 18:37:45
            # Field:release_id: v1.9.0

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
            """

        os.makedirs(self.compose_dir, exist_ok=True)
        with open(self.file, "w") as f:
            f.write(content)

class DockerClient:
    def __init__(self):
        self.client = docker.from_env()
    def remove(self,pat='deploy'):
        for container in self.client.containers.list():
            if pat in container.name:
                print(f'start to remove {container.name}')
                container.stop()
                container.remove()
                print(f'done')
                return
    def create(self,img):
        self.remove()
        c = Compose()
        c.create(img)

lp=LpTyper()

@lp.add
def create(img:str):
    DockerClient().create(img)

if __name__ == "__main__":
    lp.exec(*sys.argv[1:])



