#!/usr/bin/env python3
"""
通用路网下载工具
支持按地址名称或经纬度坐标下载 OpenStreetMap 路网数据
"""

import osmnx as ox
import pickle
import argparse
import json
import os
from datetime import datetime

class RoadNetworkDownloader:
    """路网下载器"""

    # 支持的路网类型
    NETWORK_TYPES = ['walk', 'bike', 'drive', 'drive_service', 'all', 'all_private']

    # 默认搜索范围（米）
    DEFAULT_DISTANCE = 3000

    # 默认保存目录
    DEFAULT_SAVE_DIR = 'road_networks'

    def __init__(self, save_dir=None):
        """
        初始化下载器

        参数:
            save_dir: 路网保存目录
        """
        self.save_dir = save_dir or self.DEFAULT_SAVE_DIR
        os.makedirs(self.save_dir, exist_ok=True)

    def download_by_address(self, address, network_type='walk', distance=None):
        """
        按地址名称下载路网

        参数:
            address: 地址名称，如 "Beijing, China" 或 "上海市黄浦区"
            network_type: 路网类型 - 'walk', 'bike', 'drive', 'all'
            distance: 搜索范围（米），None 表示下载整个区域边界

        返回:
            NetworkX Graph 路网图
        """
        print(f"正在下载 '{address}' 的 {network_type} 路网...")

        try:
            if distance:
                # 按地址中心点 + 范围下载
                location = ox.geocode(address)
                G = ox.graph_from_point(location, dist=distance, network_type=network_type)
            else:
                # 按地址边界下载整个区域
                G = ox.graph_from_place(address, network_type=network_type)

            print(f"下载完成: {len(G.nodes)} 个节点, {len(G.edges)} 条边")
            return G, address

        except Exception as e:
            print(f"下载失败: {e}")
            return None, address

    def download_by_coordinates(self, lat, lon, network_type='walk', distance=3000, name=None):
        """
        按经纬度坐标下载路网

        参数:
            lat: 纬度
            lon: 经度
            network_type: 路网类型
            distance: 搜索范围（米）
            name: 地点名称（用于命名保存文件）

        返回:
            NetworkX Graph 路网图
        """
        location_name = name or f"point_{lat}_{lon}"
        print(f"正在下载坐标 ({lat}, {lon}) 的 {network_type} 路网...")

        try:
            G = ox.graph_from_point((lat, lon), dist=distance, network_type=network_type)
            print(f"下载完成: {len(G.nodes)} 个节点, {len(G.edges)} 条边")
            return G, location_name

        except Exception as e:
            print(f"下载失败: {e}")
            return None, location_name

    def save_network(self, G, name, network_type, save_format='pkl'):
        """
        保存路网数据

        参数:
            G: 路网图
            name: 地点名称
            network_type: 路网类型
            save_format: 保存格式 - 'pkl', 'graphml', 'geojson'

        返回:
            保存的文件路径
        """
        if G is None:
            return None

        # 生成文件名（处理特殊字符）
        safe_name = name.replace(',', '_').replace(' ', '_').replace('/', '_')
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        base_filename = f"{safe_name}_{network_type}_{timestamp}"

        filepath = None

        if save_format == 'pkl' or save_format == 'pickle':
            filepath = os.path.join(self.save_dir, f"{base_filename}.pkl")
            with open(filepath, 'wb') as f:
                pickle.dump(G, f)

        elif save_format == 'graphml':
            filepath = os.path.join(self.save_dir, f"{base_filename}.graphml")
            ox.save_graphml(G, filepath)

        elif save_format == 'geojson':
            # 转换为节点和边的 GeoDataFrame
            filepath_nodes = os.path.join(self.save_dir, f"{base_filename}_nodes.geojson")
            filepath_edges = os.path.join(self.save_dir, f"{base_filename}_edges.geojson")

            nodes, edges = ox.graph_to_gdfs(G)
            nodes.to_file(filepath_nodes, driver='GeoJSON')
            edges.to_file(filepath_edges, driver='GeoJSON')

            filepath = filepath_edges  # 返回边文件路径

        # 保存元数据
        metadata = {
            'name': name,
            'network_type': network_type,
            'nodes': len(G.nodes),
            'edges': len(G.edges),
            'timestamp': timestamp,
            'filepath': filepath
        }
        metadata_path = os.path.join(self.save_dir, f"{base_filename}_meta.json")
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, ensure_ascii=False, indent=2)

        print(f"路网已保存: {filepath}")
        return filepath

    def load_network(self, filepath):
        """
        加载已保存的路网

        参数:
            filepath: .pkl 文件路径

        返回:
            NetworkX Graph 路网图
        """
        with open(filepath, 'rb') as f:
            G = pickle.load(f)
        print(f"已加载路网: {len(G.nodes)} 个节点, {len(G.edges)} 条边")
        return G

    def download_multiple_types(self, location, location_type='address',
                                network_types=['walk', 'drive'],
                                distance=3000, name=None):
        """
        下载多种类型的路网

        参数:
            location: 地址或坐标
            location_type: 'address' 或 'coordinates'
            network_types: 要下载的路网类型列表
            distance: 搜索范围
            name: 地点名称

        返回:
            dict: {network_type: Graph}
        """
        networks = {}

        for ntype in network_types:
            if location_type == 'address':
                G, loc_name = self.download_by_address(location, ntype, distance)
            else:
                lat, lon = location
                G, loc_name = self.download_by_coordinates(lat, lon, ntype, distance, name)

            if G:
                networks[ntype] = G
                self.save_network(G, loc_name, ntype)

        return networks


def download_network(location_input, network_type='walk', distance=3000,
                     save_dir='road_networks', save_format='pkl', name=None):
    """
    快捷函数：下载并保存路网

    参数:
        location_input: 地址名称字符串，或 (lat, lon) 元组
        network_type: 路网类型
        distance: 搜索范围
        save_dir: 保存目录
        save_format: 保存格式
        name: 自定义地点名称（用于保存文件）

    返回:
        Graph: 路网图
        str: 保存的文件路径

    使用示例:
        # 按地址下载
        G, filepath = download_network("Beijing, China", network_type='walk')

        # 按坐标下载
        G, filepath = download_network((39.9042, 116.4074), network_type='drive', distance=5000)

        # 按坐标下载并自定义名称
        G, filepath = download_network((39.9042, 116.4074), network_type='drive', name='北京')

        # 多种类型
        G_walk, filepath_walk = download_network("上海市", network_type='walk')
        G_drive, filepath_drive = download_network("上海市", network_type='drive')
    """
    downloader = RoadNetworkDownloader(save_dir)

    # 判断输入类型
    if isinstance(location_input, str):
        # 地址名称
        G, loc_name = downloader.download_by_address(location_input, network_type, distance)
    elif isinstance(location_input, tuple) and len(location_input) == 2:
        # 经纬度坐标
        lat, lon = location_input
        G, loc_name = downloader.download_by_coordinates(lat, lon, network_type, distance, name)
    else:
        raise ValueError("location_input 必须是地址字符串或 (lat, lon) 元组")

    if G:
        filepath = downloader.save_network(G, name or loc_name, network_type, save_format)
        return G, filepath

    return None, None


def cli_main():
    """命令行入口"""
    parser = argparse.ArgumentParser(
        description='下载 OpenStreetMap 路网数据',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
示例:
  # 按地址下载步行路网
  python download_road_network.py --address "Beijing, China" --type walk

  # 按坐标下载驾车路网
  python download_road_network.py --lat 39.9042 --lon 116.4074 --type drive --distance 5000

  # 下载多种类型路网
  python download_road_network.py --address "上海市黄浦区" --multi
        '''
    )

    parser.add_argument('--address', type=str, help='地址名称，如 "Beijing, China"')
    parser.add_argument('--lat', type=float, help='纬度')
    parser.add_argument('--lon', type=float, help='经度')
    parser.add_argument('--type', type=str, default='walk',
                       choices=['walk', 'bike', 'drive', 'drive_service', 'all'],
                       help='路网类型 (默认: walk)')
    parser.add_argument('--distance', type=int, default=3000,
                       help='搜索范围，单位米 (默认: 3000)')
    parser.add_argument('--multi', action='store_true',
                       help='下载多种路网类型 (walk, bike, drive)')
    parser.add_argument('--save-dir', type=str, default='road_networks',
                       help='保存目录 (默认: road_networks)')
    parser.add_argument('--format', type=str, default='pkl',
                       choices=['pkl', 'graphml', 'geojson'],
                       help='保存格式 (默认: pkl)')

    args = parser.parse_args()

    downloader = RoadNetworkDownloader(args.save_dir)

    # 验证输入
    if not args.address and (args.lat is None or args.lon is None):
        parser.error('必须提供 --address 或 --lat 和 --lon')

    # 执行下载
    if args.multi:
        # 下载多种类型
        if args.address:
            location = args.address
            location_type = 'address'
        else:
            location = (args.lat, args.lon)
            location_type = 'coordinates'

        networks = downloader.download_multiple_types(
            location, location_type,
            network_types=['walk', 'bike', 'drive'],
            distance=args.distance
        )

        print(f"\n已下载 {len(networks)} 种路网类型")

    elif args.address:
        # 按地址下载单类型
        G, name = downloader.download_by_address(args.address, args.type, args.distance)
        if G:
            downloader.save_network(G, name, args.type, args.format)

    else:
        # 按坐标下载单类型
        G, name = downloader.download_by_coordinates(
            args.lat, args.lon, args.type, args.distance
        )
        if G:
            downloader.save_network(G, name, args.type, args.format)


# ============ 预定义的中国城市坐标 ============

CHINA_CITY_COORDS = {
    '北京': (39.9042, 116.4074),
    '上海': (31.2304, 121.4737),
    '广州': (23.1291, 113.2644),
    '深圳': (22.5431, 114.0579),
    '杭州': (30.2741, 120.1551),
    '南京': (32.0603, 118.7969),
    '武汉': (30.5928, 114.3055),
    '成都': (30.5728, 104.0668),
    '西安': (34.3416, 108.9398),
    '重庆': (29.5630, 106.5516),
    '天津': (39.3434, 117.3616),
    '苏州': (31.2990, 120.5853),
    '郑州': (34.7466, 113.6254),
    '长沙': (28.2282, 112.9388),
    '青岛': (36.0671, 120.3826),
    '大连': (38.9140, 121.6147),
    '厦门': (24.4798, 118.0894),
    '沈阳': (41.8057, 123.4315),
    '哈尔滨': (45.8038, 126.5350),
    '昆明': (25.0389, 102.7183),
}


def quick_download_city(city_name, network_type='walk', distance=3000):
    """
    快速下载中国主要城市路网

    参数:
        city_name: 城市名称（需在预定义列表中）
        network_type: 路网类型
        distance: 搜索范围

    返回:
        Graph, filepath

    示例:
        G, filepath = quick_download_city('北京', network_type='walk', distance=5000)
    """
    if city_name not in CHINA_CITY_COORDS:
        # 尝试按地址下载
        return download_network(f"{city_name}, China", network_type, distance)

    coords = CHINA_CITY_COORDS[city_name]
    return download_network(coords, network_type, distance, name=city_name)


# ============ 测试示例 ============

if __name__ == "__main__":
    import sys

    # 如果有命令行参数，使用 CLI
    if len(sys.argv) > 1:
        cli_main()
    else:
        # 交互式示例
        print("=" * 60)
        print("路网下载工具 - 使用示例")
        print("=" * 60)

        # 示例1：按地址下载
        print("\n示例1: 按地址下载")
        G, filepath = download_network("Beijing, China", network_type='walk', distance=2000)

        # 示例2：按坐标下载
        print("\n示例2: 按坐标下载")
        G, filepath = download_network(
            (31.2304, 121.4737),  # 上海坐标
            network_type='drive',
            distance=2000,
            save_dir='road_networks'
        )

        # 示例3：快速下载预定义城市
        print("\n示例3: 快速下载预定义城市")
        G, filepath = quick_download_city('杭州', network_type='walk', distance=3000)

        print("\n" + "=" * 60)
        print("所有路网已保存到 road_networks 目录")
        print("=" * 60)