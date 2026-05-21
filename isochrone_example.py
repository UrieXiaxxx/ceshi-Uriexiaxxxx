#!/usr/bin/env python3
"""
使用 osmnx 计算步行/骑车/驾车等时圈
基于 OpenStreetMap 路网数据
"""

import osmnx as ox
import geopandas as gpd
import numpy as np
import matplotlib.pyplot as plt
from shapely.geometry import Point, Polygon, MultiPolygon
from shapely.ops import unary_union
import networkx as nx
import warnings
warnings.filterwarnings('ignore')

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS']
plt.rcParams['axes.unicode_minus'] = False

# 交通方式速度配置 (km/h)
TRAVEL_SPEEDS = {
    'walk': 4.5,      # 步行
    'bike': 15,       # 骑自行车
    'drive': 40,      # 驾车（城市道路）
}

# 等时圈时间阈值 (分钟)
ISOCHRONE_TIMES = [5, 10, 15, 20, 30]


def download_network(place_name, network_type='walk'):
    """
    下载指定区域的路网数据

    参数:
        place_name: 地名，如 "Beijing, China" 或经纬度中心点
        network_type: 路网类型 - 'walk', 'bike', 'drive', 'drive_service'

    返回:
        NetworkX MultiDiGraph 路网图
    """
    print(f"正在下载 {place_name} 的 {network_type} 路网数据...")

    # 方式1：通过地名下载
    try:
        G = ox.graph_from_place(place_name, network_type=network_type)
    except:
        # 方式2：通过中心点和距离下载
        # 示例：北京天安门坐标
        lat, lon = 39.9042, 116.4074
        dist = 5000  # 5公里范围
        G = ox.graph_from_point((lat, lon), dist=dist, network_type=network_type)

    print(f"路网节点数: {len(G.nodes)}, 边数: {len(G.edges)}")
    return G


def add_travel_time(G, travel_speed_kmh):
    """
    给路网的每条边添加行程时间属性

    参数:
        G: 路网图
        travel_speed_kmh: 速度 (km/h)

    返回:
        带有时间属性的图
    """
    travel_speed_mpm = travel_speed_kmh * 1000 / 60  # 转换为 米/分钟

    for u, v, data in G.edges(data=True):
        # 边的长度（米）
        length = data.get('length', 0)
        # 计算行程时间（分钟）
        data['time'] = length / travel_speed_mpm

    return G


def calculate_isochrone(G, center_point, time_minutes, travel_speed_kmh):
    """
    计算指定时间阈值内的等时圈

    参数:
        G: 路网图
        center_point: 起点 (lat, lon)
        time_minutes: 时间阈值 (分钟)
        travel_speed_kmh: 速度 (km/h)

    返回:
        GeoDataFrame 包含等时圈多边形
    """
    # 添加时间属性
    G = add_travel_time(G, travel_speed_kmh)

    # 找到离起点最近的节点
    nearest_node = ox.distance.nearest_nodes(G, center_point[1], center_point[0])

    # 计算从起点到所有节点的最短时间路径
    # 使用 time 作为权重
    try:
        travel_times = nx.single_source_dijkstra_path_length(
            G, nearest_node, cutoff=time_minutes, weight='time'
        )
    except Exception as e:
        print(f"路径计算错误: {e}")
        return None

    # 找出在时间阈值内的节点
    nodes_within_time = list(travel_times.keys())

    if len(nodes_within_time) == 0:
        return None

    # 获取这些节点的坐标
    node_coords = []
    for node in nodes_within_time:
        lat = G.nodes[node]['y']
        lon = G.nodes[node]['x']
        node_coords.append(Point(lon, lat))

    # 创建 GeoDataFrame
    nodes_gdf = gpd.GeoDataFrame(geometry=node_coords, crs='EPSG:4326')

    # 转换到投影坐标系进行缓冲和边界计算
    nodes_gdf_projected = nodes_gdf.to_crs('EPSG:3857')

    # 使用凸包或缓冲来创建等时圈边界
    # 方法1: 凸包 (Convex Hull) - 更精确的边界
    # 方法2: 缓冲 - 更平滑的边界

    # 先对节点进行缓冲，然后合并
    buffer_distance = 100  # 米
    buffered_nodes = nodes_gdf_projected.buffer(buffer_distance)

    # 合合所有缓冲区域
    merged_area = unary_union(buffered_nodes)

    # 提取外部边界（凸包）
    isochrone_polygon = merged_area.convex_hull

    # 如果凸包太小，使用缓冲区域本身
    if isochrone_polygon.area < 1000:
        isochrone_polygon = merged_area

    # 转回 WGS84 坐标系
    isochrone_gdf = gpd.GeoDataFrame(geometry=[isochrone_polygon], crs='EPSG:3857')
    isochrone_gdf = isochrone_gdf.to_crs('EPSG:4326')

    return isochrone_gdf


def calculate_all_isochrones(G, center_point, times=ISOCHRONE_TIMES, travel_speed_kmh=4.5):
    """
    计算所有时间阈值的等时圈

    参数:
        G: 路网图
        center_point: 起点
        times: 时间阈值列表
        travel_speed_kmh: 速度

    返回:
        GeoDataFrame 包含所有等时圈
    """
    isochrones = []

    for time_min in sorted(times, reverse=True):  # 从大到小计算
        print(f"计算 {time_min} 分钟等时圈...")
        iso = calculate_isochrone(G, center_point, time_min, travel_speed_kmh)
        if iso is not None:
            iso['time_minutes'] = time_min
            iso['travel_mode'] = 'walk' if travel_speed_kmh <= 5 else 'bike' if travel_speed_kmh <= 20 else 'drive'
            isochrones.append(iso)

    if len(isochrones) > 0:
        all_isochrones = gpd.GeoDataFrame(
            data={'time_minutes': [i['time_minutes'].iloc[0] for i in isochrones]},
            geometry=[i.geometry.iloc[0] for i in isochrones],
            crs='EPSG:4326'
        )
        return all_isochrones
    return None


def plot_isochrones(G, isochrones_gdf, center_point, title="等时圈图"):
    """
    绘制等时圈图

    参数:
        G: 路网图
        isochrones_gdf: 等时圈 GeoDataFrame
        center_point: 起点
        title: 图标题
    """
    fig, ax = plt.subplots(figsize=(12, 10))

    # 绘制路网
    ox.plot_graph(G, ax=ax, node_size=0, edge_color='gray', edge_linewidth=0.5, show=False, close=False)

    # 定义颜色渐变（从深到浅，时间从小到大）
    colors = plt.cm.viridis(np.linspace(0.2, 0.8, len(isochrones_gdf)))

    # 绘制等时圈（从大到小，形成嵌套效果）
    for i, (idx, row) in enumerate(isochrones_gdf.iterrows()):
        polygon = row.geometry
        time = row['time_minutes']
        color = colors[len(colors) - 1 - i]  # 反转颜色顺序

        if isinstance(polygon, (Polygon, MultiPolygon)):
            gpd.GeoSeries([polygon]).plot(
                ax=ax,
                facecolor=color,
                edgecolor='black',
                linewidth=2,
                alpha=0.6
            )
            # 添加标签
            centroid = polygon.centroid
            ax.annotate(
                f'{time}分钟',
                (centroid.x, centroid.y),
                fontsize=10,
                ha='center',
                color='white',
                weight='bold'
            )

    # 绘制起点
    ax.plot(center_point[1], center_point[0], 'r*', markersize=20, label='起点')

    ax.set_title(title, fontsize=14)
    ax.legend(loc='upper right')

    plt.tight_layout()
    return fig, ax


def main_example():
    """
    完整示例：计算北京天安门周边的等时圈
    """
    # ===== 配置参数 =====
    # 起点坐标（北京天安门）
    center_point = (39.9042, 116.4074)

    # 搜索半径（米）
    search_distance = 5000

    # 时间阈值（分钟）
    times = [5, 10, 15, 20]

    # ===== 步骤1：下载路网 =====
    print("=" * 60)
    print("步骤1: 下载路网数据")
    print("=" * 60)

    # 下载步行路网
    G_walk = ox.graph_from_point(center_point, dist=search_distance, network_type='walk')
    print(f"步行路网: {len(G_walk.nodes)} 个节点, {len(G_walk.edges)} 条边")

    # 下载骑行路网（需要手动设置）
    # 骑行路网通常使用步行路网，但速度不同

    # 下载驾车路网
    G_drive = ox.graph_from_point(center_point, dist=search_distance, network_type='drive')
    print(f"驾车路网: {len(G_drive.nodes)} 个节点, {len(G_drive.edges)} 条边")

    # ===== 步骤2：计算步行等时圈 =====
    print("\n" + "=" * 60)
    print("步骤2: 计算步行等时圈")
    print("=" * 60)

    isochrones_walk = calculate_all_isochrones(
        G_walk,
        center_point,
        times=times,
        travel_speed_kmh=TRAVEL_SPEEDS['walk']
    )

    if isochrones_walk is not None:
        # 绘制步行等时圈
        fig, ax = plot_isochrones(
            G_walk,
            isochrones_walk,
            center_point,
            title=f"步行等时圈 (速度: {TRAVEL_SPEEDS['walk']} km/h)"
        )
        plt.savefig('isochrone_walk.png', dpi=150, bbox_inches='tight')
        print("步行等时圈图已保存: isochrone_walk.png")

        # 保存 GeoJSON
        isochrones_walk.to_file('isochrone_walk.geojson', driver='GeoJSON')
        print("步行等时圈数据已保存: isochrone_walk.geojson")

    # ===== 步骤3：计算骑车等时圈 =====
    print("\n" + "=" * 60)
    print("步骤3: 计算骑车等时圈")
    print("=" * 60)

    isochrones_bike = calculate_all_isochrones(
        G_walk,  # 使用步行路网（骑行也可通行）
        center_point,
        times=times,
        travel_speed_kmh=TRAVEL_SPEEDS['bike']
    )

    if isochrones_bike is not None:
        fig, ax = plot_isochrones(
            G_walk,
            isochrones_bike,
            center_point,
            title=f"骑车等时圈 (速度: {TRAVEL_SPEEDS['bike']} km/h)"
        )
        plt.savefig('isochrone_bike.png', dpi=150, bbox_inches='tight')
        print("骑车等时圈图已保存: isochrone_bike.png")

        isochrones_bike.to_file('isochrone_bike.geojson', driver='GeoJSON')
        print("骑车等时圈数据已保存: isochrone_bike.geojson")

    # ===== 步骤4：计算驾车等时圈 =====
    print("\n" + "=" * 60)
    print("步骤4: 计算驾车等时圈")
    print("=" * 60)

    isochrones_drive = calculate_all_isochrones(
        G_drive,
        center_point,
        times=times,
        travel_speed_kmh=TRAVEL_SPEEDS['drive']
    )

    if isochrones_drive is not None:
        fig, ax = plot_isochrones(
            G_drive,
            isochrones_drive,
            center_point,
            title=f"驾车等时圈 (速度: {TRAVEL_SPEEDS['drive']} km/h)"
        )
        plt.savefig('isochrone_drive.png', dpi=150, bbox_inches='tight')
        print("驾车等时圈图已保存: isochrone_drive.png")

        isochrones_drive.to_file('isochrone_drive.geojson', driver='GeoJSON')
        print("驾车等时圈数据已保存: isochrone_drive.geojson")

    # ===== 步骤5：汇总统计 =====
    print("\n" + "=" * 60)
    print("步骤5: 等时圈面积统计")
    print("=" * 60)

    def calculate_area_km2(gdf):
        """计算面积（平方公里）"""
        gdf_proj = gdf.to_crs('EPSG:3857')
        return gdf_proj.geometry.area / 1e6

    print("\n步行等时圈面积:")
    if isochrones_walk is not None:
        for idx, row in isochrones_walk.iterrows():
            area = calculate_area_km2(gpd.GeoDataFrame(geometry=[row.geometry], crs='EPSG:4326'))
            print(f"  {row['time_minutes']}分钟: {area:.2f} km²")

    print("\n骑车等时圈面积:")
    if isochrones_bike is not None:
        for idx, row in isochrones_bike.iterrows():
            area = calculate_area_km2(gpd.GeoDataFrame(geometry=[row.geometry], crs='EPSG:4326'))
            print(f"  {row['time_minutes']}分钟: {area:.2f} km²")

    print("\n驾车等时圈面积:")
    if isochrones_drive is not None:
        for idx, row in isochrones_drive.iterrows():
            area = calculate_area_km2(gpd.GeoDataFrame(geometry=[row.geometry], crs='EPSG:4326'))
            print(f"  {row['time_minutes']}分钟: {area:.2f} km²")

    print("\n完成！所有等时圈数据和图片已生成。")


def custom_isochrone_example():
    """
    自定义参数示例
    """
    # 用户可修改的参数
    params = {
        'center_lat': 39.9042,       # 起点纬度
        'center_lon': 116.4074,      # 起点经度
        'search_radius': 3000,       # 搜索半径（米）
        'times': [5, 10, 15, 20],    # 时间阈值（分钟）
        'walk_speed': 4.5,           # 步行速度 km/h
        'bike_speed': 15,            # 骑车速度 km/h
        'drive_speed': 40,           # 驾车速度 km/h
    }

    center_point = (params['center_lat'], params['center_lon'])

    # 计算等时圈
    G = ox.graph_from_point(center_point, dist=params['search_radius'], network_type='walk')

    # 单一交通方式计算
    for mode, speed in [('walk', params['walk_speed']),
                        ('bike', params['bike_speed'])]:
        isochrones = calculate_all_isochrones(G, center_point, params['times'], speed)
        if isochrones:
            print(f"\n{mode} 等时圈计算完成")
            print(isochrones)


if __name__ == "__main__":
    # 运行完整示例
    main_example()

    # 或运行自定义示例
    # custom_isochrone_example()