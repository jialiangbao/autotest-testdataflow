"""
@author 贾良宝
@desc 生成测试用例信息集 (适配 src/testcase 扁平化目录结构)
@date 2024/10/21
"""
import importlib
import inspect
import os
from pathlib import Path
from src.utils.path_util import PathUtil


class GenerateCaseListTest:
    """
    该类用于生成测试用例信息集。
    适配结构：直接在 src/testcase/ 目录下扫描 *_test.py 文件。
    """

    def __init__(self):
        """
        初始化方法，用于设置项目相关的路径信息。
        """
        self.project_path = PathUtil.project_root_path()
        self.caselist_file = os.path.join(self.project_path, "caseList.cfg")
        self.test_path = os.path.join(self.project_path, "src", "testcase")

    def gener_modules_name(self):
        """
        【核心修改】直接解析 src/testcase 根目录下的所有模块名称。
        查找所有以 '_test.py' 结尾的文件，将其转换为模块导入路径。
        :return: 模块名称列表 (例如: ['src.testcase.backup_flow_test'])
        """
        modules_name = []
        test_path_obj = Path(self.test_path)

        if not test_path_obj.exists():
            print(f"警告: 测试用例目录不存在 -> {self.test_path}")
            return modules_name

        # rglob('*_test.py') 会递归查找所有子目录下的测试文件
        for file_path in test_path_obj.rglob('testdataflow_*_test.py'):
            # 排除 __init__.py 等干扰项
            if file_path.name.startswith('__'):
                continue

            # 计算相对于项目根目录的路径
            relative_path = file_path.relative_to(self.project_path)
            # 将路径分隔符转换为点号，去掉 .py 后缀，形成 Python 模块路径
            module_name = str(relative_path).replace(os.sep, ".")[:-3]
            modules_name.append(module_name)

        return modules_name

    def gener_methods(self, module_name):
        """
        解析给定模块中的测试方法信息。
        """
        try:
            module = importlib.import_module(module_name)
        except Exception as e:
            print(f"导入模块失败 {module_name}: {e}")
            return []

        classes = [clsname for (clsname, fullname) in inspect.getmembers(module, inspect.isclass)]
        methods = []
        for clsname in classes:
            if "Test" in clsname:
                cls_obj = getattr(module, clsname)
                for (method_name, method) in inspect.getmembers(cls_obj, inspect.isfunction):
                    if "test" in method_name:
                        method_info = {
                            "class_name": clsname,
                            "method_name": method_name,
                            "method": method
                        }
                        methods.append(method_info)
        return methods

    def parsing_comment(self, method):
        """
        解析给定测试方法的注释内容。
        """
        comment = method.__doc__
        if comment:
            items = [item.strip() for item in comment.split("|")]
            return items
        # 为了健壮性，如果没有注释，返回空列表并打印警告，防止脚本中断
        print(f"警告: 方法 {method} 没有注释！")
        return []

    def generator_case(self):
        """
        主流程方法：生成测试用例信息并存储到配置文件中。
        """
        try:
            # 1. 清空或创建配置文件
            with open(self.caselist_file, "w", encoding="utf-8") as f:
                f.truncate(0)

            # 2. 【修改】直接获取所有模块，不再区分产品目录
            modules_name = self.gener_modules_name()
            print(f"共发现 {len(modules_name)} 个测试模块")

            cases = []
            # 3. 遍历模块，提取用例信息
            for module_name in modules_name:
                module_methods = self.gener_methods(module_name)

                for module_method in module_methods:
                    class_name = module_method["class_name"]
                    method_name = module_method["method_name"]
                    method_obj = module_method["method"]

                    # 构建用例唯一标识 path
                    module_file_part = module_name.replace(".", "/") + ".py"
                    path = f"{module_file_part}::{class_name}::{method_name}"

                    # 解析注释
                    items = self.parsing_comment(method_obj)

                    case = {"path": path}
                    for j, item in enumerate(items):
                        case[f"item_{str(j)}"] = item
                    cases.append(case)

            # 4. 写入文件 (不再需要 pro_name)
            self.process_cases(cases, "item_1")

        except Exception as e:
            import traceback
            print(f"生成测试用例信息集时出现严重错误: {e}")
            traceback.print_exc()

    def process_cases(self, cases, method):
        """
        【修改】去掉了 pro_name 参数，直接按 item_value 分组写入。
        """
        if not cases:
            print("警告: 未找到任何测试用例，跳过生成。")
            return

        unique_item_values = set()
        item_paths = {}
        item_descriptions = {}

        for entry in cases:
            # 如果注释解析失败，item 可能不存在，做一下容错
            item_value = entry.get(method, "unknown")
            unique_item_values.add(item_value)

            if item_value not in item_paths:
                item_paths[item_value] = []
                item_descriptions[item_value] = []

            item_paths[item_value].append(entry['path'])
            item_descriptions[item_value].append(' '.join(entry.get('item_0', '').split()).replace(',', ';'))

        with open(self.caselist_file, 'a', encoding='utf-8') as f:
            for item_value in sorted(unique_item_values):
                paths_str = ','.join(item_paths[item_value])
                descriptions_str = ','.join(item_descriptions[item_value])
                # 输出每组的用例路径、描述和数量
                f.write(f"{item_value}_case={paths_str}\n")
                f.write(f"{item_value}_case_des={descriptions_str}\n")
                f.write(f"{item_value}_case_count={len(item_paths[item_value])}\n")


if __name__ == "__main__":
    gener = GenerateCaseListTest()
    gener.generator_case()