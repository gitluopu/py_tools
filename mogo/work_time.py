
from datetime import datetime

s = """
上班打卡: 09:06:31
下班打卡: 18:36:45

上班打卡: 09:06:58
下班打卡: 18:31:09

上班打卡: 09:02:49
下班打卡: 18:31:58

上班打卡: 09:08:20
下班打卡: 18:35:21

上班打卡: 09:10:39
下班打卡: 18:30:52
"""
s = """

上班打卡: 09:09:06
下班打卡: 18:31:26
上班打卡: 09:09:30
下班打卡: 18:31:38
上班打卡: 08:51:09
下班打卡: 18:01:45
"""

time1 = datetime.strptime("08:27:42", "%H:%M:%S")
time2 = datetime.strptime("20:30:42", "%H:%M:%S")
l = [e for e in s.split("\n") if len(e)>0]
l1 = [e for e in l if "上班" in e]
l2 = [e for e in l if "下班" in e]
sec=0
for i,j in zip(l1,l2):
    t1 = datetime.strptime(i.split(" ")[1], "%H:%M:%S")
    t2 = datetime.strptime(j.split(" ")[1], "%H:%M:%S")
    sec+=(t2-t1).total_seconds()
avg = ((sec/60/60)-10)/5
print(sec/60)
#7.56
#476-2380
#2830
#90
#8*60*5
print((time2-time1).total_seconds()/60)