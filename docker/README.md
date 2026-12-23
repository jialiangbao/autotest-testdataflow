## Jenkins 执行节点

在项目根目录构建：

```bash
docker build -f docker/Dockerfile -t autotest-testdataflow-agent:py314 .
```

镜像以非 root 用户运行 Jenkins inbound agent，包含固定版本 Python、uv.lock 依赖及无头 Chromium，不开放 SSH/VNC，也不需要挂载 Docker socket。

使用受保护的环境文件提供 `JENKINS_URL`、`JENKINS_SECRET`、`JENKINS_AGENT_NAME=autotest-testdataflow-agent`、`JENKINS_WEB_SOCKET=true`。环境文件不得提交到仓库。

## 流水线配置

导入 `jenkins/config1.xml`，安装 Active Choices 插件，并审批 XML 中的用例选择脚本；分支的 `caseList.cfg` 提供复选用例列表。新增用例后执行 `python -m src.generate_case_list_test` 并提交列表。

配置两个 Jenkins 凭据：

- `testdataflow-api-key`：Secret Text，TestDataFlow 的 read/write API Key。
- `testdataflow-ui-user`：Username with password，专用 UI 测试账号。

将任务参数 `target_url` 改为实际服务地址；`config` 仅保存非敏感测试数据。定时规则为 `TZ=Asia/Shanghai`、`H 2 * * *`，每天北京时间 02 点内运行，未选择用例时执行全部收集到的用例。

流水线先收集并同步用例，再执行 UI 测试；即使断言或结果上传失败，也独立发布 JUnit、Allure 报告并保留原始制品。目标项目默认 key 为 `TDF`、名称为 `testdataflow`。

安装 `pipeline-stage-view`、`pipeline-graph-view` 和 `allure-jenkins-plugin` 插件。任务首页显示 Stage View，侧栏 Stages 显示执行结构图；Allure Report 提供测试分类、步骤和附件，原始 JSON/PNG 制品不是可浏览报告的替代品。

在 Manage Jenkins → Tools 配置 Allure Commandline：名称必须为 `Allure 2.43.0`，Allure 版本为 `2`，工具目录为执行节点上的 `/home/jenkins/agent/tools/allure-2.43.0`。使用官方 Maven 分发包并校验 SHA-512 后安装；此目录位于持久化 agent 挂载中，非 root 的 Jenkins 用户必须有读取和执行权限。Allure CLI 不包含在当前节点镜像中。

执行结构为 `Checkout → Collect cases → Sync cases → Run selected tests → Upload results → Publish reports`。后两个阶段位于 `post/always` 中，只处理本次真实生成的 JUnit；上传失败不会阻止报告发布，未执行测试时不会伪造结果。Checkout 仅清理当前工作区的报告目录，避免复用上一轮制品。

执行前通过被测产品 `/health` 读取真实版本，并将版本、目标地址及北京时间开始时间保存为 `test-results/product.json`。运行名称为 `autotest-testdataflow-版本号-时间戳`，例如 `autotest-testdataflow-0.1.0-20261222223000`；时间戳格式为 `yyyyMMddHHmmss`。版本和开始时间在上传时复用，不重新读取可能已升级的产品；构建号、提交号和 Jenkins 链接仍保留在运行元数据里。版本读取失败时停止执行，不上传无版本或沿用旧版本的结果。

## 独立用例执行

功能用例按账号与国际化、项目概览、模块、用例库、测试运行与 JUnit、API Key、外部 API 分组。每条用例使用独立浏览器会话并自行准备唯一测试项目及数据，不依赖前一条用例；删除场景只删除自身创建的记录，不执行全局数据清理。用例结束时自动清理其创建的项目，已主动删除的项目按 404 忽略。API Key 生命周期用例会明确撤销自身创建的密钥。全量执行会新增独立测试数据，建议在专用测试环境验证，不要把业务生产实例作为默认回归靶场。

```bash
python src/generate_case_list_test.py
python run_test.py "src/testcase/testdataflow_cases_test.py::TestDataFlowCasesTest::test_case_page_size[20]"
python -m pytest tests -o "python_files=test_*.py" -o addopts= -q
```

`caseList.cfg` 来自真实 pytest 收集结果，参数化的每一种情况均有独立节点，能在 Jenkins 中单独选择。新增用例后必须重新生成列表。

## 本地运行与同步

复制 `config.example.json` 为被忽略的 `config.json`，填写实际地址及测试账号；也可使用 `TDF_TEST_URL`、`TDF_TEST_USERNAME`、`TDF_TEST_PASSWORD` 覆盖。Windows 需要安装 Chrome。

```bash
python run_test.py --collect-only
python run_test.py
python -m src.tdf_sync sync-cases
python -m src.tdf_sync upload-results --run-name local-validation
```

同步命令需要环境变量 `TDF_URL` 和 `TDF_TOKEN`。不要在命令行、构建参数或提交文件中写入真实密钥。旧的 `supervisord.conf` 仅为模板遗留，当前 Dockerfile 不使用它。
