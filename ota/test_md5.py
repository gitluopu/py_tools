
import hashlib
# https://mygateway.zhidaozhixing.com/api/artifact/openApi/config/selfCheck

# params = {
#             'product': 'mogohub.tencentcloudcr.com/autocar/jinlv:MAP_RoboBus_B1_4.5.5.1_hotfix_20240823_release'                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        ,
#             'vehicleConfSn': 'JLSHA63666D'
#         }


def get_file_md5(file_path: str) -> str:
    with open(file_path, 'rb') as f:
        md5_hash = hashlib.md5()
        while chunk := f.read(4096):
            md5_hash.update(chunk)
    return md5_hash.hexdigest()


print(get_file_md5(r'D:\adsa\配置中心\666D\car_config_JLSHA63666D_2025-01-02.tar'))
print(get_file_md5(r'D:\adsa\配置中心\666D\map_config_113_4.5.5.tar'))



