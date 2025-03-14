
from datetime import datetime

"""
每天减去90分钟 总共450分钟
如果平均8h的话 总共2400分钟
总共 2850分钟
"""
s = """
10
上班打卡: 09:15:00
下班打卡: 18:33:12
11
上班打卡: 09:10:18
下班打卡: 18:36:16
12
上班打卡: 09:19:02
下班打卡: 20:49:35
13
上班打卡: 08:58:59
下班打卡: 18:40:41

"""

# time1 = datetime.strptime("08:27:42", "%H:%M:%S")
# time2 = datetime.strptime("20:30:42", "%H:%M:%S")

class WorkTime:
    no_pay_min = 90
    week_day = 5
    def __init__(self) -> None:
        self.days = 0
        self.sec = 0

    @property
    def min(self):
        return self.sec / 60
    
    @property
    def hour(self):
        return self.min / 60
    
    def hmin(self,m):
        t = divmod(m,60)
        return (int(t[0]),int(t[1]))
    
    @property
    def avg(self):
        return self.hmin(self.min/self.days)
    
    def expect(self,h,min):
        d = (h*60+min)*self.week_day + self.no_pay_min*self.week_day
        if self.week_day == self.days:
            a = 0
        else:
            a = (d - self.min) / (self.week_day - self.days)
        # print(f'aaaa={a} {d} {self.min}')
        return self.hmin(a)

    def deal(self,s:str)->None:
        l = [e for e in s.split("\n") if len(e)>0]
        l1 = [e for e in l if "上班" in e]
        l2 = [e for e in l if "下班" in e]
        for i,j in zip(l1,l2):
            t1 = datetime.strptime(i.split(" ")[1], "%H:%M:%S")
            t2 = datetime.strptime(j.split(" ")[1], "%H:%M:%S")
            self.sec+=(t2-t1).total_seconds()
            self.days+=1
    
wt = WorkTime()
wt.deal(s)
t = wt.avg
t1 = wt.expect(8,30)
d = {
    'days':wt.days,
    'avg':f'{t[0]}:{t[1]}',
    'rel_avg':f'{t[0]-1}:{t[1]-30}',
    'to_do': f'{t1[0]}:{t1[1]}',
}
for key,val in d.items():
    print(f'{key}: {val}')



