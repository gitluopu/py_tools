
from datetime import datetime

"""
每天减去90分钟 总共450分钟
如果平均8h的话 总共2400分钟
总共 2850分钟
"""
s = """

上班打卡: 09:09:06
下班打卡: 18:31:26
04
上班打卡: 09:09:30
下班打卡: 18:31:38
05
上班打卡: 08:51:09
下班打卡: 18:01:45
06
上班打卡: 08:27:42
下班打卡: 20:29:10
07
上班打卡: 08:56:33
下班打卡: 18:32:06
"""

def get_dec()->float:
    return 90*5

def get_all_suppose(h:float)->float:
    return h*60*5 + get_dec()

def get_mins(sec:float):
    return sec/60 - get_dec()

def get_hours(sec:float):
    return get_mins(sec)/60

def get_mins_avg(sec:float):
    return get_mins(sec)/5

def get_hours_avg(sec:float):
    return get_hours(sec)/5

def get_hours_mins_avg(sec:float):
    t =  divmod(get_mins_avg(sec),60)
    return (int(t[0]),int(t[1]))

# time1 = datetime.strptime("08:27:42", "%H:%M:%S")
# time2 = datetime.strptime("20:30:42", "%H:%M:%S")
l = [e for e in s.split("\n") if len(e)>0]
l1 = [e for e in l if "上班" in e]
l2 = [e for e in l if "下班" in e]
sec=0
for i,j in zip(l1,l2):
    t1 = datetime.strptime(i.split(" ")[1], "%H:%M:%S")
    t2 = datetime.strptime(j.split(" ")[1], "%H:%M:%S")
    sec+=(t2-t1).total_seconds()

print(get_all_suppose(8))
print(get_all_suppose(8.5))
print(get_mins(sec))
print(get_hours(sec))
print(get_mins_avg(sec))
print(get_hours_avg(sec))
t = get_hours_mins_avg(sec)
print(f'{t[0]}:{t[1]}')

# print((time2-time1).total_seconds()/60)