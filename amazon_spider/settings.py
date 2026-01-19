# settings.py - 亚马逊分布式采集系统 [高并发提速版]
COOKIES_ENABLED = False  # 彻底禁用 Scrapy 自动处理 Cookie，完全由中间件掌控

BOT_NAME = 'amazon_spider'
SPIDER_MODULES = ['amazon_spider.spiders']
NEWSPIDER_MODULE = 'amazon_spider.spiders'

# =============================================================================
# 1. Scrapy-Redis 分布式配置
# =============================================================================
SCHEDULER = "scrapy_redis.scheduler.Scheduler"
DUPEFILTER_CLASS = "scrapy_redis.dupefilter.RFPDupeFilter"

# 允许暂停和恢复（持久化）
SCHEDULER_PERSIST = True

# Redis 连接地址
REDIS_URL = 'redis://127.0.0.1:6379'

# =============================================================================
# 2. 速度与并发控制 [狂暴模式优化]
# =============================================================================
# 提高全局并发数
CONCURRENT_REQUESTS = 24

# 彻底取消下载延迟，提高采集频率（靠快代理的动态 IP 来抗封锁）
DOWNLOAD_DELAY = 0
RANDOMIZE_DOWNLOAD_DELAY = False

# 针对单个域名的并发限制提升
CONCURRENT_REQUESTS_PER_DOMAIN = 16
CONCURRENT_REQUESTS_PER_IP = 0

# 超时设置：针对代理环境，设置 15 秒超时，防止慢 IP 拖慢整体速度
DOWNLOAD_TIMEOUT = 10

# =============================================================================
# 3. 中间件配置 (Downloader Middlewares)
# =============================================================================
DOWNLOADER_MIDDLEWARES = {
    # 禁用默认 UA，启用自定义随机 UA
    'scrapy.downloadermiddlewares.useragent.UserAgentMiddleware': None,
    'amazon_spider.middlewares.RandomUserAgentMiddleware': 400,

    # 邮编注入中间件
    'amazon_spider.middlewares.ZipCodeCookieMiddleware': 450,

    # 动态代理中间件（对接快代理 TPS）
    'amazon_spider.middlewares.DynamicProxyMiddleware': 500,

    # 禁用默认 Cookie 管理器，由 ZipCodeCookieMiddleware 完全控制
    'scrapy.downloadermiddlewares.cookies.CookiesMiddleware': None,
}

# =============================================================================
# 4. 数据持久化配置 (Item Pipelines)
# =============================================================================
ITEM_PIPELINES = {
    # 开启 Excel 自动保存管道
    'amazon_spider.pipelines.AmazonSpiderPipeline': 300,
}

# =============================================================================
# 5. 反爬与兼容性设置
# =============================================================================
# 忽略 Robots 协议
ROBOTSTXT_OBEY = False

# 禁用重定向：防止 IP 被封后跳转到验证码页面导致爬虫迷路
REDIRECT_ENABLED = False

# 允许 404 响应到达爬虫，以便记录不存在的商品
HTTPERROR_ALLOWED_CODES = [404]

# 默认请求头
DEFAULT_REQUEST_HEADERS = {
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
    'Accept-Language': 'en-US,en;q=0.9',
}

# =============================================================================
# 6. 运行环境设置 (Python 3.13 兼容)
# =============================================================================
LOG_LEVEL = 'INFO'

# 统一日志格式：YYYY-MM-DD HH:MM:SS
LOG_FORMAT = '%(asctime)s [%(name)s] %(levelname)s: %(message)s'
LOG_DATEFORMAT = '%Y-%m-%d %H:%M:%S'

REQUEST_FINGERPRINTER_IMPLEMENTATION = '2.7'
TWISTED_REACTOR = 'twisted.internet.asyncioreactor.AsyncioSelectorReactor'
FEED_EXPORT_ENCODING = 'utf-8'

# 针对一些旧版本的错误，强制开启异步调度器刷新
SCHEDULER_FLUSH_ON_START = False