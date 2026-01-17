import scrapy
import re
import datetime
import dateparser
import json
import os
from scrapy_redis.spiders import RedisSpider
from amazon_spider.items import AmazonProductItem


class AmazonDistSpider(RedisSpider):
    name = "amazon_dist"
    redis_key = 'amazon:requests'

    # 垃圾文字黑名单
    BULLET_BLACKLIST = [
        "go to your orders", "start the return", "free shipping option", "drop off",
        "leave!", "return this item", "money back", "customer service",
        "full refund", "eligible for return"
    ]

    def parse(self, response, **kwargs):
        # 0. 反爬虫检测
        if "captcha" in response.url or "Robot Check" in response.text:
            self.logger.error(f"❌ [验证码拦截] {response.url}")
            return

        # 1. 全页预扫描 (这就是刚才报错缺失的那个函数)
        page_details = self._parse_all_details_once(response)

        item = AmazonProductItem()
        item['crawl_time'] = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        item['site'] = 'US'
        item['asin'] = response.url.split('/dp/')[-1].split('/')[0].split('?')[0]

        # 2. 标题抓取
        meta_title = response.xpath('//meta[@name="title"]/@content').get()
        visible_title = self._get_text_from_list(response, ['//span[@id="productTitle"]/text()', '//h1/span/text()'])
        item['title'] = visible_title if visible_title else (meta_title if meta_title else "N/A")

        # 3. 品牌抓取 (优先查参数表里的 Brand)
        item['brand'] = page_details.get('brand', page_details.get('manufacturer', self._get_clean_brand(response)))

        # 4. 价格抓取
        item['current_price'] = self._get_precise_price(response)
        bb_price = self._get_buybox_price(response)
        item['buybox_price'] = bb_price if bb_price else item['current_price']

        orig = response.xpath('//span[@data-a-strike="true"]//span[@class="a-offscreen"]/text()').get()
        item['original_price'] = orig.strip() if orig else "N/A"

        item['buybox_shipping'] = self._get_text_from_list(response, [
            '//span[@data-csa-c-delivery-price]/@data-csa-c-delivery-price',
            '//div[@id="mir-layout-loaded-comparison-row-2"]//span/text()'
        ]) or "FREE"

        # 5. FBA 判定 (严格模式)
        item['is_fba'] = self._detect_fulfillment_strict(response)

        # 6. 配送时间 (取最快)
        date_txt, days_int = self._calculate_delivery_metrics(response)
        item['delivery_date'] = date_txt
        item['delivery_time'] = days_int

        # 7. 是否定制
        # 调用专门的定制判断逻辑
        item['is_customized'] = self._detect_customization(response)

        # 8. 详情参数映射
        item['model_number'] = page_details.get('model_number', 'N/A')
        item['part_number'] = page_details.get('part_number', 'N/A')
        item['country_of_origin'] = page_details.get('country_of_origin', 'N/A')
        item['best_sellers_rank'] = page_details.get('best_sellers_rank', 'N/A')
        item['manufacturer'] = page_details.get('manufacturer', 'N/A')
        item['product_type'] = page_details.get('product_type', 'N/A')
        item['first_available_date'] = page_details.get('date_first_available', 'N/A')
        item['item_dimensions'] = page_details.get('item_dimensions', 'N/A')
        item['item_weight'] = page_details.get('item_weight', 'N/A')
        item['package_dimensions'] = page_details.get('package_dimensions', 'N/A')
        item['package_weight'] = page_details.get('package_weight', 'N/A')

        # 9. 库存抓取 (只抓可见文本)
        stock_text = self._get_text_from_list(response, ['//div[@id="availability"]/span/text()'])
        item['stock_status'] = stock_text.strip() if stock_text else "In Stock"

        if "only" in item['stock_status'].lower():
            count = re.search(r'(\d+)', item['stock_status'])
            item['stock_count'] = int(count.group(1)) if count else 999
        elif "out of stock" in item['stock_status'].lower():
            item['stock_count'] = 0
        else:
            item['stock_count'] = 999

            # 10. 五点描述 (精准定位)
        bullets = response.xpath('//div[@id="feature-bullets"]//ul/li//span[@class="a-list-item"]//text()').getall()
        if not bullets:
            bullets = response.xpath(
                '//div[contains(@class,"a-expander-content")]//ul/li//span[@class="a-list-item"]//text()').getall()

        clean_bullets = []
        for b in bullets:
            txt = b.strip()
            if not txt or len(txt) < 2: continue

            is_spam = False
            for spam in self.BULLET_BLACKLIST:
                if spam in txt.lower(): is_spam = True; break

            if not is_spam: clean_bullets.append(txt)

        item['bullet_points'] = "\n".join(clean_bullets)

        # 11. 长描述 (图文混排)
        item['long_description'] = self._get_mixed_description(response)

        # 12. 图片链接 (换行分隔)
        img_urls = []
        try:
            img_script = response.xpath('//script[contains(text(), "colorImages")]/text()').get()
            if img_script:
                urls = re.findall(r'"hiRes":"(https://[^"]+)"', img_script) or re.findall(r'"large":"(https://[^"]+)"',
                                                                                          img_script)
                img_urls = list(set(urls))
            else:
                img_urls = response.xpath('//div[@id="imgTagWrapperId"]/img/@src').getall()
        except:
            pass
        item['image_urls'] = "\n".join(img_urls)

        # 13. UPC/EAN/类目
        upc_set = set(re.findall(r'"upc":"(\d+)"', response.text))
        if 'upc' in page_details: upc_set.add(page_details['upc'])
        upc_set.update(re.findall(r'UPC\s*[:#]?\s*(\d{12})', response.text))
        item['upc_list'] = ",".join(list(upc_set))
        item['ean_list'] = ",".join(list(set(re.findall(r'"gtin13":"(\d+)"', response.text))))

        parent = re.search(r'"parentAsin":"(\w+)"', response.text)
        item['parent_asin'] = parent.group(1) if parent else item['asin']
        vars = re.findall(r'"asin":"(\w+)"', response.text)
        item['variation_asins'] = ",".join(list(set(vars) - {item['asin'], item['parent_asin']}))

        cids = re.findall(r'node=(\d+)',
                          "".join(response.xpath('//div[@id="wayfinding-breadcrumbs_feature_div"]//a/@href').getall()))
        item['category_ids'] = ",".join(cids)
        item['root_category_id'] = cids[0] if cids else "N/A"
        item['category_tree'] = " > ".join(
            response.xpath('//div[@id="wayfinding-breadcrumbs_feature_div"]//li//a/text()').getall()).strip()

        item['source_html'] = response.text

        self.logger.info(f"✅ ASIN: {item['asin']} | Title: {item['title'][:20]}... | FBA: {item['is_fba']}")
        yield item

    # ================= 工具方法 (Helper Methods) =================

    def _parse_all_details_once(self, response):
        """
        全页扫描逻辑，提取 Product Information 表格内容。
        """
        d = {}
        # 扫描表格行
        for row in response.xpath('//th/../..//tr'):
            k = row.xpath('normalize-space(./th)').get()
            v = row.xpath('normalize-space(./td)').get()
            if k and v: self._map(d, k, v)
        # 扫描列表项
        for s in response.xpath('//li/span/span[contains(@class, "a-text-bold")]'):
            k = s.xpath('normalize-space(./text())').get()
            v = s.xpath('normalize-space(./following-sibling::span)').get()
            if k and v: self._map(d, k.replace(':', ''), v)

        gl = re.search(r'"gl_product_group_type":"([^"]+)"', response.text)
        if gl: d['product_type'] = gl.group(1)
        return d

    def _map(self, d, k, v):
        """字段名映射"""
        k = k.lower()
        if 'model number' in k:
            d['model_number'] = v
        elif 'part number' in k:
            d['part_number'] = v
        elif 'country of origin' in k:
            d['country_of_origin'] = v
        elif 'best sellers rank' in k:
            d['best_sellers_rank'] = v
        elif 'manufacturer' in k:
            d['manufacturer'] = v
        elif 'brand' in k:
            d['brand'] = v  # 专门为 Brand 字段增加的映射
        elif 'date first available' in k:
            d['date_first_available'] = v
        elif 'upc' in k:
            d['upc'] = v
        elif 'weight' in k and 'item' in k:
            d['item_weight'] = v
        elif 'weight' in k and 'package' in k:
            _, w = self._sdw(v);
            d['package_weight'] = w if w != "N/A" else "N/A"
        elif 'dimensions' in k:
            dim, _ = self._sdw(v)
            if 'package' in k:
                d['package_dimensions'] = dim
            else:
                d['item_dimensions'] = dim

    def _detect_fulfillment_strict(self, response):
        """FBA 严格判定"""
        # 1. 优先匹配结构化标签
        buybox = response.xpath('//div[@id="tabular-buybox"]//tr')
        for row in buybox:
            label = row.xpath(
                './/span[contains(text(), "Ships from")]/text() | .//span[contains(text(), "Shipper")]/text()').get()
            if label:
                value = row.xpath('.//span[contains(@class, "a-color-base")]/text()').get() or ""
                if value and "amazon" not in value.lower(): return "FBM"
                if value and "amazon" in value.lower(): return "FBA"

        # 2. 文本扫码兜底
        blob = " ".join(
            response.xpath('//div[@id="rightCol"]//text() | //div[@id="tabular-buybox"]//text()').getall()).lower()
        match = re.search(r'(ships from|shipper / seller)\s*[:\s]*([a-z0-9\s]+)', blob)
        if match:
            seller_name = match.group(2).strip()
            if "amazon" not in seller_name: return "FBM"

        if "fulfilled by amazon" in blob or "prime" in blob or "amazon.com" in blob: return "FBA"
        return "FBA"

    def _calculate_delivery_metrics(self, response):
        """取最早配送日期"""
        texts = response.xpath(
            '//*[@data-csa-c-delivery-time]//text() | //div[contains(@class,"delivery-message")]//text()').getall()
        full_text = " ".join(texts)

        today = datetime.datetime.now()
        min_days = 999
        best_date_str = "N/A"

        matches = re.finditer(
            r'(Tomorrow|Today|Jan(?:uary)?\.?\s+\d+|Feb(?:ruary)?\.?\s+\d+|Mar(?:ch)?\.?\s+\d+|Apr(?:il)?\.?\s+\d+|May\.?\s+\d+|Jun(?:e)?\.?\s+\d+|Jul(?:y)?\.?\s+\d+|Aug(?:ust)?\.?\s+\d+|Sep(?:tember)?\.?\s+\d+|Oct(?:ober)?\.?\s+\d+|Nov(?:ember)?\.?\s+\d+|Dec(?:ember)?\.?\s+\d+)',
            full_text, re.IGNORECASE)

        found_any = False
        for m in matches:
            raw = m.group(1)
            days = 999
            if "today" in raw.lower():
                days = 0
            elif "tomorrow" in raw.lower():
                days = 1
            else:
                try:
                    dt = dateparser.parse(raw, settings={'PREFER_DATES_FROM': 'future'})
                    if dt:
                        if dt.month < today.month and today.month == 12:
                            dt = dt.replace(year=today.year + 1)
                        elif dt.year < today.year:
                            dt = dt.replace(year=today.year)
                        days = (dt.date() - today.date()).days
                except:
                    continue

            if days >= 0 and days < min_days:
                min_days = days
                best_date_str = raw
                found_any = True

        if found_any: return best_date_str, str(min_days)
        return "N/A", "N/A"

    def _detect_customization(self, response):
        """
        判断是否为定制产品 (Customized / Personalization)
        逻辑：多维度检测，只要满足任意一条即判定为 Yes
        """

        # 1. [文本证据] 检查按钮文字 (忽略大小写)
        # XPath 1.0 不支持 lower()，使用 translate 模拟忽略大小写匹配 "customize now"
        # 匹配 <button>Customize now</button> 或 <span>Customize Now</span>
        if response.xpath(
                '//*[contains(translate(text(), "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz"), "customize now")]'):
            return "Yes"

        # 2. [提示语证据] 检查特定的提示文本
        # 匹配 "This product needs to be customized before adding to cart."
        texts = " ".join(
            response.xpath('//div[@id="rightCol"]//text() | //div[@id="tabular-buybox"]//text()').getall()).lower()
        if "needs to be customized" in texts or "customization required" in texts:
            return "Yes"

        return "No"

    def _get_mixed_description(self, response):
        """长描述图文混排提取"""
        nodes = response.xpath('//div[contains(@class,"aplus")]//*[self::p or self::img]')
        if not nodes:
            nodes = response.xpath('//*[@id="productDescription"]//*[self::p or self::img]')

        content_parts = []
        for node in nodes:
            src = node.xpath('./@src | ./@data-src').get()
            if src:
                if "pixel" not in src and "transparent" not in src:
                    content_parts.append(f"\n[Image: {src.strip()}]\n")
            else:
                text = "".join(node.xpath('.//text()').getall()).strip()
                if text and len(text) > 5:
                    content_parts.append(text)

        if not content_parts:
            json_desc = re.search(r'"description"\s*:\s*"([^"]+)"', response.text)
            if json_desc:
                try:
                    decoded = json_desc.group(1).encode('utf-8').decode('unicode_escape')
                    clean = re.sub(r'<[^>]+>', '\n', decoded)
                    return clean.strip()[:4000]
                except:
                    pass

        return "\n".join(content_parts)[:10000]

    def _get_precise_price(self, r):
        p = r.xpath('//span[@class="a-offscreen"]/text()').get()
        if p and "$" in p: return p.strip()
        w, f = r.xpath('//span[@class="a-price-whole"]/text()').get(), r.xpath(
            '//span[@class="a-price-fraction"]/text()').get()
        return f"${w.replace('.', '')}.{f.strip()}" if w and f else "N/A"

    def _get_buybox_price(self, r):
        candidates = [
            '//*[@id="tabular-buybox"]//span[@class="a-offscreen"]/text()',
            '//*[@id="buybox"]//span[@class="a-offscreen"]/text()',
            '//*[@id="newBuyBoxPrice"]//text()',
            '//*[@id="priceToPay"]//span[@class="a-offscreen"]/text()',
            '//*[@id="price_inside_buybox"]/text()',
        ]
        for xp in candidates:
            t = r.xpath(xp).get()
            if t and re.search(r"\d", t): return t.strip()
        return None

    def _sdw(self, s):
        if not s: return "N/A", "N/A"
        p = s.split(';')
        return p[0].strip(), p[1].strip() if len(p) > 1 else "N/A"

    def _get_clean_brand(self, r):
        return re.sub(r'Visit the | Store|Brand: ', '', r.xpath('//a[@id="bylineInfo"]/text()').get() or "",
                      flags=re.IGNORECASE).strip() or "N/A"

    def _get_text_from_list(self, r, xps):
        for x in xps:
            v = r.xpath(x).get()
            if v: return v.strip()
        return None