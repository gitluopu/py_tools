
from contextlib import contextmanager

@contextmanager
def my_contex():
    try:
        a = 1
        raise Exception()
        yield
    finally:
        print(f'c finally')

with my_contex():
    print(f'in context')
else:
    print(f'out context')




print(f'end')

docker run -d -i --net=host -v /root/.ssh-bianyi:/root/.ssh -v /data1/make-src/CAR/mydeploy-agent:/make-src -v /data1/make-data/CAR/mydeploy-agent_88962:/data -w /home/mogo/catkin_ws --name Myflow-MAKE_88962 mogohub.tencentcloudcr.com/op/autocar-basic:jetson5.1.3-noetic-20241203 bash


docker exec -i Myflow-MAKE_88962 bash -c set -ex && [ -f /opt/ros/melodic/setup.bash ] && source /opt/ros/melodic/setup.bash || source /opt/ros/noetic/setup.bash && && if [ 0 != 0 ] ; then exit 1; fi

docker exec -i system-master_default_1 bash -c set -ex && [ -f /opt/ros/melodic/setup.bash ] && source /opt/ros/melodic/setup.bash || source /opt/ros/noetic/setup.bash && && if [ 0 != 0 ] ; then exit 1; fi