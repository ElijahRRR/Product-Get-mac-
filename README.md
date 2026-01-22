# 亚马逊产品采集模块

跨平台 Scrapy + Redis 分布式爬虫，支持 **macOS** 和 **Windows**。

## 快速开始

### 1. 安装依赖
```bash
pip install -r requirements.txt
```

### 2. 安装 Redis

**macOS:**
```bash
brew install redis
brew services start redis
```

**Windows:**
- 下载安装: https://github.com/tporadowski/redis/releases
- 或使用项目内置的 `Redis-x64-3.0.504` 目录

### 3. 配置代理（可选）
```bash
cp config/secrets_示例.py config/secrets.py
# 编辑 secrets.py 填入你的快代理 API 凭证
```

## 运行

```bash
# 交互选择文件
python start_spider.py

# 指定文件路径
python start_spider.py /path/to/asins.xlsx

# 快速测试 (内置 ASIN)
python run_test.py
```

## 说明

- Redis 会自动检测并尝试启动（macOS/Windows）
- 未配置代理时自动切换到无代理模式
- 采集数据保存在 `产品采集数据/` 目录

---

## 更新日志

### v3.2 (2026-01-22)
- ✨ **Windows 兼容性**: Redis 自动启动支持 Windows (服务/exe)
- ✨ **macOS Redis 自动启动**: 使用 `brew services` 自动启动
- ✨ **无代理模式**: 未配置代理时自动禁用，输出警告
- 🐛 **修复** macOS 拖拽文件路径转义问题
- 🐛 **修复** scrapy-redis 0.9.1 兼容性问题
- 🗑️ 删除 Windows Redis 文件（改用独立安装）
