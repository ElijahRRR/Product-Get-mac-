亚马逊产品采集模块

macOS 使用步骤
1. 安装 Python 3.9+（建议用虚拟环境）。
2. 安装依赖：
   `pip install -r requirements.txt`
3. 安装并启动 Redis：
   `brew install redis`
   `brew services start redis`
4. 配置代理（如需）：
   复制 `config/secrets_example.py` 为 `config/secrets.py` 并填写配置。

运行
- 交互选择文件：`python start_spider.py`
- 指定文件路径：`python start_spider.py /path/to/asins.xlsx`
- 直接测试注入：`python run_test.py`

说明
- `Redis-x64-3.0.504` 为 Windows 版本目录，macOS 可忽略。
- 若文件选择窗口无法弹出，脚本会提示你在命令行输入路径。
