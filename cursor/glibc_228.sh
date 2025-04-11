#!/bin/bash
#ubuntu18.04 cursor login failed need to upgrade glibc
# 第一步：添加软件源
echo "deb http://security.debian.org/debian-security buster/updates main" | tee -a /etc/apt/sources.list

# 第二步：更新软件源
echo "正在更新软件源..."
sudo apt update

# 第三步：处理公钥缺失问题
MISSING_KEYS=$(sudo apt update 2>&1 | grep "NO_PUBKEY" | awk '{print $NF}')
if [ -n "$MISSING_KEYS" ]; then
    echo "检测到公钥缺失，正在获取公钥..."
    sudo apt-key adv --keyserver keyserver.ubuntu.com --recv-keys $MISSING_KEYS
fi

# 第四步：重新更新软件包
echo "重新更新软件包..."
sudo apt update

# 可选项：查看软件包可更新列表
echo "查看软件包可更新列表..."
sudo apt list --upgradable

# 第五步：安装 libc6
echo "正在安装 libc6..."
sudo apt install -y libc6-dev libc6

# 查看服务器当前版本
echo "查看服务器当前 GLIBC 版本..."
ldd --version

echo "升级完成！"