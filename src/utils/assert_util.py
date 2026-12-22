import allure

from utils.allure_util import AllureUtil
from utils.cmd_util import CmdUtil


class AssertUtil:

    @staticmethod
    @allure.step("校验过滤文件: {file_type_list}")
    def assert_file_type(file_type_list, result):
        flag = True
        AllureUtil.allure_step_no(f"查询结果：{result}")
        failed_file_list = []
        for file_type in file_type_list:
            if file_type in result:
                flag = False
                failed_file_list.append(file_type)
        AllureUtil.allure_step_no(f"过滤文件类型：{failed_file_list}")
        if not flag:
            raise ValueError(f"文件类型{failed_file_list}过滤失败！")

    @staticmethod
    @allure.step("判断文件夹下文件是否过滤: {file_dir_list}")
    def assert_dir_empt(restor_dir, backup_linux, file_dir_list):

        for dir_name in file_dir_list:
            # -maxdepth 1 只看一层，-mindepth 1 排除目录自身，这样只会输出直接子项
            cmd = (
                f"test -d {restor_dir}/{dir_name} && "
                f"find {restor_dir}/{dir_name} -mindepth 1 -maxdepth 1 -print -quit"
            )
            result = CmdUtil.remote_linux_cmd(backup_linux, cmd=cmd, flag="")
            assert result.strip() == "", f"文件夹 {dir_name} 下存在文件/子目录：\n{result}"


    @staticmethod
    @allure.step("校验字典数据一致性")
    def assert_dict_equal(expected: dict, actual: dict):
        """
        校验两个字典相同key的value是否一致
        :param expected: 期望数据
        :param actual: 页面实际数据
        """

        differences = {}

        for key, expected_value in expected.items():

            # 只比较两个字典都存在的key
            if key in actual:
                actual_value = actual[key]

                if str(expected_value) != str(actual_value):
                    differences[key] = {
                        "expected": expected_value,
                        "actual": actual_value
                    }

        if differences:
            error_msg = "数据校验失败:\n"

            for key, value in differences.items():
                error_msg += (
                    f"{key}: "
                    f"期望={value['expected']}, "
                    f"实际={value['actual']}\n"
                )

            raise AssertionError(error_msg)

        return True
