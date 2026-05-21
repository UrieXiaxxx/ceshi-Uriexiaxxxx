#!/usr/bin/env python3
"""
高德地图POI搜索工具

功能：
1. 支持多关键词批量搜索POI
2. 自动分页获取全部数据
3. 支持按POI类型代码搜索
4. 结果保存为CSV和JSON格式
5. QPS限流保护

使用前提：
- 已在高德开放平台注册开发者账号
- 已创建应用并获取"Web服务"类型的API Key

API文档参考：
- POI搜索接口：https://lbs.amap.com/api/webservice/guide/api/search
- POI分类码表：https://lbs.amap.com/api/webservice/guide/api/search/#search
"""

import requests
import time
import json
import pandas as pd
import os
from typing import List, Dict, Optional

# ==================== 配置区 ====================

# API Key（需要替换为你的实际Key）
# 获取方式：
# 1. 登录高德开放平台控制台 https://console.amap.com
# 2. 进入 "应用管理" → "我的应用"
# 3. 点击 "创建新应用"
# 4. 添加Key时选择 "Web服务"（重要：不是Web端）
AMAP_API_KEY = "7d59140ffe0955df085301b04dec0521"  # 高德Web服务API Key

# API接口地址
AMAP_POI_TEXT_URL = "https://restapi.amap.com/v3/place/text"
AMAP_POI_POLYGON_URL = "https://restapi.amap.com/v3/place/polygon"  # 多边形区域搜索
AMAP_POI_DETAIL_URL = "https://restapi.amap.com/v3/place/detail"   # POI详情

# 常用POI类型代码（参考高德POI分类码表）
POI_TYPE_CODES = {
    # 餐饮服务
    '餐饮服务': '050000',
    '中餐厅': '050100',
    '外国餐厅': '050200',
    '快餐厅': '050300',
    '咖啡厅': '050400',
    '茶艺馆': '050500',
    '冷饮店': '050600',
    '糕饼店': '050700',

    # 购物服务
    '购物服务': '060000',
    '购物中心': '060100',
    '百货商场': '060101',
    '超市': '060200',
    '便利店': '060300',
    '家居建材': '060400',
    '家电电子': '060500',
    '专卖店': '060600',

    # 生活服务
    '生活服务': '070000',
    '美容美发': '070100',
    '洗浴推拿': '070200',
    '洗衣店': '070300',
    '照相摄录': '070400',

    # 体育休闲
    '体育休闲': '080000',
    '运动场馆': '080100',
    '娱乐场所': '080200',
    '休闲场所': '080300',

    # 医疗保健
    '医疗保健': '090000',
    '综合医院': '090100',
    '专科医院': '090200',
    '诊所': '090300',
    '药店': '090400',

    # 住宿服务
    '住宿服务': '100000',
    '星级酒店': '100100',
    '一般酒店': '100200',
    '旅馆招待': '100300',

    # 交通设施
    '交通设施': '150000',
    '地铁站': '150700',
    '公交站': '150800',
    '停车场': '150900',

    # 金融保险
    '金融保险': '160000',
    '银行': '160100',
    'ATM': '160200',

    # 公司企业
    '公司企业': '180000',

    # 道路附属
    '道路附属': '190000',
    '加油站': '190100',
}

# 请求配置
DEFAULT_OFFSET = 20  # 每页记录数（最大20）
DEFAULT_EXTENSIONS = "base"  # base=基本信息，all=详细信息
REQUEST_INTERVAL = 0.2  # 请求间隔秒数（避免QPS超限）
MAX_PAGES = 100  # 最大分页数限制


# ==================== 核心函数 ====================

class AmapPOISearcher:
    """高德地图POI搜索器"""

    def __init__(self, api_key=None):
        """
        初始化搜索器

        参数:
            api_key: API Key，如果不提供则使用默认配置
        """
        self.api_key = api_key or AMAP_API_KEY
        if self.api_key == "YOUR_API_KEY":
            print("警告：请替换 AMAP_API_KEY 为你的实际Key")
            print("获取方法：高德开放平台 → 应用管理 → 创建应用 → 添加Key（选择Web服务）")

    def search_poi(
        self,
        keywords: str,
        city: str = None,
        city_limit: bool = True,
        types: str = None,
        offset: int = DEFAULT_OFFSET,
        page: int = 1,
        extensions: str = DEFAULT_EXTENSIONS
    ) -> Optional[Dict]:
        """
        POI关键词搜索

        参数:
            keywords: 搜索关键词（支持多个用|分隔）
            city: 城市名称（中文）或adcode
            city_limit: 是否限制在城市内搜索
            types: POI类型代码（可选）
            offset: 每页记录数（1-20）
            page: 页码（从1开始）
            extensions: base或all

        返回:
            API返回的JSON数据字典，失败返回None
        """
        params = {
            "key": self.api_key,
            "keywords": keywords,
            "offset": offset,
            "page": page,
            "extensions": extensions,
        }

        if city:
            params["city"] = city
            params["citylimit"] = str(city_limit).lower()

        if types:
            params["types"] = types

        try:
            resp = requests.get(AMAP_POI_TEXT_URL, params=params, timeout=10)
            resp.raise_for_status()
            data = resp.json()

            if data.get("status") == "1":
                return data
            else:
                print(f"API错误: {data.get('info', '未知错误')}")
                return None

        except requests.exceptions.Timeout:
            print("请求超时")
            return None
        except requests.exceptions.RequestException as e:
            print(f"请求失败: {e}")
            return None

    def search_all_pois(
        self,
        keywords: str,
        city: str = None,
        types: str = None,
        max_pages: int = MAX_PAGES,
        extensions: str = DEFAULT_EXTENSIONS,
        verbose: bool = True
    ) -> List[Dict]:
        """
        获取关键词的全部POI数据（自动分页）

        参数:
            keywords: 搜索关键词
            city: 城市
            types: POI类型代码
            max_pages: 最大分页数
            extensions: base或all
            verbose: 是否显示进度

        返回:
            POI列表
        """
        all_pois = []
        page = 1

        while page <= max_pages:
            result = self.search_poi(
                keywords=keywords,
                city=city,
                types=types,
                page=page,
                extensions=extensions
            )

            if not result or not result.get("pois"):
                break

            pois = result["pois"]
            all_pois.extend(pois)

            if verbose:
                total_count = result.get("count", "0")
                print(f"  第{page}页: 获取{len(pois)}条, 总数{total_count}")

            # 检查是否还有更多页
            if len(pois) < DEFAULT_OFFSET:
                break

            page += 1
            time.sleep(REQUEST_INTERVAL)

        return all_pois

    def batch_search(
        self,
        keywords_list: List[str],
        city: str = None,
        types: str = None,
        extensions: str = DEFAULT_EXTENSIONS,
        verbose: bool = True
    ) -> List[Dict]:
        """
        批量搜索多个关键词

        参数:
            keywords_list: 关键词列表
            city: 城市
            types: POI类型代码
            extensions: base或all
            verbose: 是否显示进度

        返回:
            全部POI列表（包含关键词标记）
        """
        all_results = []

        for keyword in keywords_list:
            if verbose:
                print(f"\n搜索: {keyword}")

            pois = self.search_all_pois(
                keywords=keyword,
                city=city,
                types=types,
                extensions=extensions,
                verbose=verbose
            )

            # 为每个POI添加搜索关键词标记
            for poi in pois:
                poi["_search_keyword"] = keyword
                poi["_search_city"] = city

            all_results.extend(pois)

            if verbose:
                print(f"  {keyword}: 获取{len(pois)}条")

        return all_results

    def parse_poi_to_dataframe(self, pois: List[Dict]) -> pd.DataFrame:
        """
        将POI列表转换为DataFrame

        参数:
            pois: POI列表

        返回:
            DataFrame
        """
        records = []

        for poi in pois:
            location = poi.get("location", ",")
            lng, lat = location.split(",") if location else (None, None)

            record = {
                "id": poi.get("id", ""),
                "name": poi.get("name", ""),
                "type": poi.get("type", ""),
                "typecode": poi.get("typecode", ""),
                "address": poi.get("address", ""),
                "lng": lng,
                "lat": lat,
                "pname": poi.get("pname", ""),  # 省份
                "cityname": poi.get("cityname", ""),  # 城市
                "adname": poi.get("adname", ""),  # 区域
                "tel": poi.get("tel", ""),
                "rating": poi.get("rating", ""),
                "cost": poi.get("cost", ""),  # 人均消费（extensions=all时返回）
                "_search_keyword": poi.get("_search_keyword", ""),
                "_search_city": poi.get("_search_city", ""),
            }
            records.append(record)

        df = pd.DataFrame(records)
        return df

    def save_results(
        self,
        pois: List[Dict],
        output_prefix: str = "poi_results",
        save_csv: bool = True,
        save_json: bool = True
    ) -> Dict[str, str]:
        """
        保存POI结果

        参数:
            pois: POI列表
            output_prefix: 输出文件前缀
            save_csv: 是否保存CSV
            save_json: 是否保存JSON

        返回:
            保存的文件路径字典
        """
        saved_files = {}

        if not pois:
            print("没有数据需要保存")
            return saved_files

        df = self.parse_poi_to_dataframe(pois)

        if save_csv:
            csv_path = f"{output_prefix}.csv"
            df.to_csv(csv_path, index=False, encoding="utf-8-sig")
            saved_files["csv"] = csv_path
            print(f"CSV已保存: {csv_path} ({len(df)}条记录)")

        if save_json:
            json_path = f"{output_prefix}.json"
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(pois, f, ensure_ascii=False, indent=2)
            saved_files["json"] = json_path
            print(f"JSON已保存: {json_path}")

        return saved_files


# ==================== 快捷函数 ====================

def quick_search(keywords: str, city: str, api_key: str = None) -> List[Dict]:
    """
    快捷搜索函数

    示例:
        pois = quick_search("优衣库", "上海")
    """
    searcher = AmapPOISearcher(api_key)
    return searcher.search_all_pois(keywords, city)


def batch_search_brands(brands: List[str], city: str, api_key: str = None) -> pd.DataFrame:
    """
    批量搜索品牌门店

    示例:
        df = batch_search_brands(["优衣库", "ZARA", "H&M"], "上海")
    """
    searcher = AmapPOISearcher(api_key)
    pois = searcher.batch_search(brands, city)
    return searcher.parse_poi_to_dataframe(pois)


def search_by_type(type_code: str, city: str, api_key: str = None) -> List[Dict]:
    """
    按POI类型搜索

    示例:
        # 搜索所有咖啡店
        pois = search_by_type("050400", "上海")

        # 搜索所有购物中心
        pois = search_by_type("060100", "北京")
    """
    searcher = AmapPOISearcher(api_key)
    return searcher.search_all_pois(keywords="", city=city, types=type_code)


# ==================== 示例与测试 ====================

def demo():
    """
    使用示例演示
    """
    print("=" * 60)
    print("高德地图POI搜索工具 - 使用示例")
    print("=" * 60)

    # 检查API Key
    if AMAP_API_KEY == "YOUR_API_KEY":
        print("\n请先设置API Key！")
        print("步骤：")
        print("1. 登录 https://console.amap.com")
        print("2. 应用管理 → 创建新应用")
        print("3. 添加Key → 选择'Web服务'")
        print("4. 复制Key到脚本中的 AMAP_API_KEY 变量")
        return

    searcher = AmapPOISearcher()

    # 示例1：搜索单个品牌
    print("\n示例1: 搜索优衣库门店（上海）")
    pois = searcher.search_all_pois("优衣库", "上海")
    df = searcher.parse_poi_to_dataframe(pois)
    print(df.head(5).to_string())

    # 示例2：批量搜索多个品牌
    print("\n示例2: 批量搜索服装品牌（北京）")
    brands = ["优衣库", "ZARA", "H&M"]
    pois = searcher.batch_search(brands, "北京")
    df = searcher.parse_poi_to_dataframe(pois)
    print(df.head(5).to_string())

    # 示例3：按POI类型搜索
    print("\n示例3: 搜索咖啡店（深圳）")
    pois = searcher.search_all_poi("", city="深圳", types="050400")
    df = searcher.parse_poi_to_dataframe(pois)
    print(df.head(5).to_string())

    # 保存结果
    print("\n保存结果...")
    searcher.save_results(pois, "demo_poi_results")


if __name__ == "__main__":
    demo()


# ==================== 使用说明 ====================
"""
【API Key获取步骤】
1. 登录高德开放平台控制台 https://console.amap.com
2. 进入 "应用管理" → "我的应用"
3. 点击 "创建新应用"
   - 应用名称：如"选址数据采集"
   - 应用类型：选择"商业/其他"
4. 创建成功后，点击 "添加Key"
   - Key名称：如"POI采集Key"
   - 服务平台：选择 "Web服务"（重要：不是Web端）
5. 复制生成的Key

【常见问题】
Q: 搜索不到数据？
A: 检查Key是否为"Web服务"类型，检查关键词是否正确

Q: QPS限制？
A: 免费用户30次/分钟，脚本已内置time.sleep(0.2)保护

Q: 每日限额？
A: 个人开发者约5000次/日，足够单城市主流品牌

Q: 坐标系？
A: 返回GCJ-02（火星坐标系），国内地图可直接用

Q: 分页数量？
A: 每页最多20条，count字段显示总数

【POI类型代码参考】
完整分类码表见：https://lbs.amap.com/api/webservice/guide/api/search/#search
脚本内置常用类型见 POI_TYPE_CODES 字典
"""