import subprocess
import sys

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

class Git:
    def __init__(self):
        self.project = {
            'custom':'http://gitlab.zhidaoauto.com/autopilot/autopilot_L3/custom.git', #https://gitlab.zhidaoauto.com/autopilot/autopilot_L3/custom/tree/master
            'deploy':'http://gitlab.zhidaoauto.com/ee/ee/mydeploy-agent.git', 
            'system':'http://gitlab.zhidaoauto.com/autopilot/autopilot_L3/system.git',
            'myserver':'http://gitlab.zhidaoauto.com/luopu/myserver.git'
        }
    def clone(self,proj:str,branch:str):
        addr = self.project.get(proj)
        if addr is None:
            print(f'Git.clone err {proj} is not exist')
            return
        l = addr.split("//")
        run_shell_cmd(f"git clone -b {branch} '{l[0]}//luopu:Lp!123789@{l[1]}'")
    def print_cmd(self,proj:str,branch:str):
        addr = self.project.get(proj)
        if addr is None:
            print(f'Git.clone err {proj} is not exist')
            return
        l = addr.split("//")
        print(f"git clone -b {branch} '{l[0]}//luopu:Lp!123789@{l[1]}'")
lp=LpTyper()

@lp.add
def clone(proj:str,branch:str):
    Git().clone(proj,branch)
@lp.add
def print_cmd(proj:str,branch:str):
    Git().print_cmd(proj,branch)
if __name__ == "__main__":
    print_cmd('myserver','master')
    # lp.exec(*sys.argv[1:])