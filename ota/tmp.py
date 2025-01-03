

# ThreadPoolExecutor
# /autocar/vehicle_monitor
# docker exec <容器名称或ID> ln -s <源文件或目录路径> <软连接目标路径>

# params = {'taskId': 1, 'taskItemId': 2, 'deviceNo': 3}
# print(params)

dev_ota-master_241231_2.0.3

mogohub.tencentcloudcr.com/service/mydeploy-agent:ota-master_Deploy_master_2.0.3_1_1_20250102_dev

docker run -it --name my_container mogohub.tencentcloudcr.com/service/mydeploy-agent:ota-master_Deploy_master_2.0.3_1_1_20250102_dev bash

docker run -it --name my_container mogohub.tencentcloudcr.com/public/deploy-agent:v1.0.0_release-arm64 bash


docker run -it --name my_container --entrypoint /bin/bash mogohub.tencentcloudcr.com/public/deploy-agent:v1.0.0_release-arm64
docker run -it --name my_container --entrypoint /bin/bash mogohub.tencentcloudcr.com/service/mydeploy-agent:ota-master_Deploy_master_2.0.3_1_1_20250102_dev

docker run -it --name my_container mogohub.tencentcloudcr.com/public/deploy-agent:road_base_build_1.0.0 /bin/bash

ssm基础镜像
mogohub.tencentcloudcr.com/op/autocar-basic:jetson5.1.3-noetic-20241203

# ota路测支持
# 50%
# 1.5天
# 1.myflow编译未走通
# 2.使用ssm模板，提供编译镜像，未通过
# 3.换回原来的myflow模板，待确认

# ota地图路径修正
# 60%
# 2天
# 1.开发完成，待联调
# 2.编写脚本，多个域控可同时切换 正式/测试 服务器
# 3.兼容老版本ota和云端
# 4.新老版本互升
# 5.软连接路径使用相对路径，以支持不同容器


# 日常问题排查
# 0.5天
# 支持现场ota升级问题


# SendTaskProcessor.on_message topic:deploy/map/48:b0:2d:4d:6e:a4/VISION_SLAM msg:{"deviceNo":"48:b0:2d:4d:6e:a4","statusUrl":"http://gateway.ee-private-dev1.myghost.zhidaoauto.com/api/deploy/openapi/queryStatus","taskId":2191,"taskItemId":2851,"taskDetailId":5834,"deployTaskType":3,"deviceType":"20","isMaster":true,"artifactId":273,"artifactType":"MAP_ARTIFACT","artifactVersion":"1.0.2","product":"vslam_beijing_1.0.2_20241018.jpg","hashType":"md5","hashValue":"6e16ff0e283bcbec1db28a693e9da985","preCheckParam":{"lowPower":0},"softType":{"value":20,"code":"LASER_SLAM","desc":"激光SLAM"},"deployUser":"luopu","deployMode":{"value":0,"code":"RIGHT_NOW","desc":"立即升级"},"key":"/data/map/dev/vslam_beijing_1.0.2_20241018.jpg","fileName":"vslam_beijing_1.0.2_20241018.jpg","filePosition":"/autocar/vehicle_monitor/VSLAM_data/","encrypt":false,"artifactPatchList":[]}