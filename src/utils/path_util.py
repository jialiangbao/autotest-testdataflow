"""
@author 贾良宝
@desc 本模块是用来读取当前项目的路径
@date 2026/4/12
"""
import os
import pathlib


class PathUtil(object):
    """ 基本描述：
            读取路径
    """

    @staticmethod
    def project_root_path():
        """
        自动获取项目根目录路径（不包含 src）
        兼容 Windows/Linux，兼容本地运行与 CI/CD 环境
        """
        # 获取当前文件的绝对路径
        current_file = pathlib.Path(__file__).resolve()

        # 假设当前文件位于: <项目根目录>/src/common/utils/xxx.py
        # 向上回溯 4 级即可得到项目根目录
        # parent 1: utils
        # parent 2: common
        # parent 3: src
        # parent 4: 项目根目录
        root_path = current_file.parent.parent.parent

        # 防御性检查：确保获取到的目录确实存在
        if not root_path.exists():
            raise FileNotFoundError(f"无法定位项目根目录，请检查文件层级结构。当前路径: {current_file}")

        return str(root_path) + os.sep


    @staticmethod
    def configs_path(pro_type):
        # 获取config.ini路径
        str_sep = os.sep
        config_path = f"{PathUtil.project_root_path()}src{str_sep}testcase{str_sep}{pro_type}{str_sep}config.ini"
        if pathlib.Path(config_path).exists():
            return config_path
        else:
            raise TypeError(f"{config_path}路径不存在")


    @staticmethod
    def get_screen_dir():
        # 获取录屏存放地址，不存在则自动创建
        str_sep = os.sep
        screen_dir = f"{PathUtil.project_root_path()}screen{str_sep}"
        pathlib.Path(screen_dir).mkdir(parents=True, exist_ok=True)
        return screen_dir


if __name__ == '__main__':
    print(PathUtil.project_root_path())
