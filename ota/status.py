import subprocess
import sys
import sqlite3
import numpy as np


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

class SqlClient:
    def __init__(self):
        self.file = f'/deploy-agent/agent.db'
        self.conn = sqlite3.connect(self.file)
        # 创建游标
        self.cur = self.conn.cursor()

    def print_all(self):
        self.cur.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = self.cur.fetchall()
        for table in tables:
            table_name = table[0]
            print(f"表名: {table_name}")
            self.cur.execute(f"SELECT * FROM {table_name}")
            rows = self.cur.fetchall()
            for row in rows:
                print(row)

    def clean_all(self):
        self.cur.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = self.cur.fetchall()
        for table in tables:
            table_name = table[0]
            try:
                self.cur.execute(f"DELETE FROM {table_name}")
                self.conn.commit()
                print(f"已成功删除表 {table_name} 中的所有条目。")
            except sqlite3.Error as e:
                print(f"删除条目时出错: {e}")

class SlaveNode:
    def __init__(self):
        self.file = '/ota/firmware/ota_slave.npy'
    def load(self):
        return np.load(self.file, allow_pickle='TRUE').item()
    def save(self,d):
        np.save(self.file, d)
    def show(self):
        print(self.load())
    def clear(self):
        self.save({})
    def modify(self,id):
        id = int(id)
        d = self.load()
        val = d.get(id)
        if val is not None:
            val['status'] = 1
            val['msg'] = 'success by mannual'
            self.save(d)
            print(f'id:{id} okay')
        else:
            print(f'id:{id} is not exist')
    def show_id(self,id):
        id = int(id)
        d = self.load()
        val = d.get(id)
        if val is not None:
            print(f'{id}: {val}')
        else:
            print(f'id:{id} is not exist')

class JsonMgr:
    def __init__(self):
        self.dir = '/opt/sunflower/publish/mqtt/'
    def remove(self):
        try:
            run_shell_cmd(f'rm {self.dir}*')
        except Exception as e:
            print(f'JsonMgr::remove except e:{e}')
lp=LpTyper()
@lp.add
def show_slave():
    SlaveNode().show()
@lp.add
def clear_slave():
    SlaveNode().clear()
@lp.add
def modify_slave(id:int):
    SlaveNode().modify(id)
@lp.add
def show_slave_id(id:int):
    SlaveNode().show_id(id)
@lp.add
def show_db():
    SqlClient().print_all()
@lp.add
def clear_all():
    JsonMgr().remove()
    SqlClient().clean_all()
    clear_slave()


if __name__ == "__main__":
    lp.exec(*sys.argv[1:])