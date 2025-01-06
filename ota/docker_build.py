FROM ubuntu:20.04

docker tag ubuntu:20.04 mogohub.tencentcloudcr.com/public/deploy-agent:road_base_1.0.0

docker push  mogohub.tencentcloudcr.com/public/deploy-agent:road_base_1.0.0


docker run -it --name road_deploy_build mogohub.tencentcloudcr.com/public/deploy-agent:road_base_1.0.0 bash

docker commit road_deploy_build mogohub.tencentcloudcr.com/public/deploy-agent:road_base_build_1.0.0

docker push mogohub.tencentcloudcr.com/public/deploy-agent:road_base_build_1.0.0



 docker exec -i Myflow-MAKE_88048 bash -c set -ex && [ -f /opt/ros/melodic/setup.bash ] && source /opt/ros/melodic/setup.bash || source /opt/ros/noetic/setup.bash && && if [ 0 != 0 ] ; then exit 1; fi

ip=172.30.13.14
mac=48:b0:2d:2f:ef:ff


dev_ota-master_241231_2.0.3

mogohub.tencentcloudcr.com/service/mydeploy-agent:ota-master_Deploy_master_2.0.3_1_1_20250102_dev

docker run -it --name my_container mogohub.tencentcloudcr.com/service/mydeploy-agent:ota-master_Deploy_master_2.0.3_1_1_20250102_dev bash

docker run -it --name my_container mogohub.tencentcloudcr.com/public/deploy-agent:v1.0.0_release-arm64 bash


docker run -it --name my_container --entrypoint /bin/bash mogohub.tencentcloudcr.com/public/deploy-agent:v1.0.0_release-arm64
docker run -it --name my_container --entrypoint /bin/bash mogohub.tencentcloudcr.com/autocar/mydeploy-agent:ota-master_Deploy_master_2.0.1_1_5_20250103_dev



mogohub.tencentcloudcr.com/autocar/mydeploy-agent:ota-master_Deploy_master_2.0.1_1_3_20250103_dev



docker run -it --name my_container mogohub.tencentcloudcr.com/public/deploy-agent:road_base_build_1.0.0 /bin/bash

ssm基础镜像
mogohub.tencentcloudcr.com/op/autocar-basic:jetson5.1.3-noetic-20241203


ota的迭代成功走通