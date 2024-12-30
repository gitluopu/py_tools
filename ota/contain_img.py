import subprocess
import sys
import os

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

lp=LpTyper()

@lp.add
def create(img:str):
    cmd_img = f'mogohub.tencentcloudcr.com/public/deploy-agent:v2.0.0_release-arm64'
    run_shell_cmd(f'docker pull {img}')
    run_shell_cmd(f'docker run --rm -i '
     f'-v /opt/sunflower:/opt/sunflower '
     f'-v /var/run/docker.sock:/var/run/docker.sock '
     f'{cmd_img} upgrade-self-new '
     f'--img={img} '
     )

@lp.add
def show_version():
    cmd_img = f'mogohub.tencentcloudcr.com/public/deploy-agent:v2.0.1_release-arm64'
    run_shell_cmd(f'docker pull {cmd_img}')
    run_shell_cmd(f'docker run --rm -i '
     f'-v /opt/sunflower:/opt/sunflower '
     f'-v /var/run/docker.sock:/var/run/docker.sock '
     f'{cmd_img} lpcmd-show-version '
     )
if __name__ == "__main__":
    lp.exec('create','mogohub.tencentcloudcr.com/public/deploy-agent:v2.0.1_release-arm64')
    # lp.exec(*sys.argv[1:])

