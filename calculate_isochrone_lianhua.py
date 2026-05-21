#!/usr/bin/env python3
"""
计算莲花国际广场等时圈
"""

import pickle
import osmnx as ox
import geopandas as gpd
import networkx as nx
import numpy as np
import matplotlib.pyplot as plt
from shapely.geometry import Point, Polygon, MultiPolygon
from shapely.ops import unary_union
import warnings
warnings.filterwarnings('ignore')

# 设置字体
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS']
plt.rcParams['axes.unicode_minus'] = False

# 交通方式速度 (km/h)
TRAVEL_SPEEDS = {
    'walk': 4.5,
    'bike': 15,
    'drive': 40,
}

# 时间阈值 (分钟)
ISOCHRONE_TIMES = [5, 10, 15, 20, 30]

# 中心点坐标
CENTER_POINT = (31.1389, 121.4006)


def add_travel_time(G, speed_kmh):
    """添加时间权重"""
    speed_mpm = speed_kmh * 1000 / 60  # 米/分钟
    for u, v, data in G.edges(data=True):
        length = data.get('length', 0)
        data['time'] = length / speed_mpm
    return G


def calculate_isochrone(G, center_point, time_minutes, speed_kmh):
    """计算单个等时圈"""
    G = add_travel_time(G, speed_kmh)

    # 找最近节点
    nearest_node = ox.distance.nearest_nodes(G, center_point[1], center_point[0])

    # 计算最短时间路径
    travel_times = nx.single_source_dijkstra_path_length(
        G, nearest_node, cutoff=time_minutes, weight='time'
    )

    nodes_within = list(travel_times.keys())
    if len(nodes_within) == 0:
        return None

    # 获取节点坐标
    node_coords = []
    for node in nodes_within:
        node_coords.append(Point(G.nodes[node]['x'], G.nodes[node]['y']))

    nodes_gdf = gpd.GeoDataFrame(geometry=node_coords, crs='EPSG:4326')
    nodes_proj = nodes_gdf.to_crs('EPSG:3857')

    # 缓冲并合并
    buffered = nodes_proj.buffer(100)
    merged = unary_union(buffered)
    isochrone_poly = merged.convex_hull

    # 转回 WGS84
    result = gpd.GeoDataFrame(geometry=[isochrone_poly], crs='EPSG:3857')
    return result.to_crs('EPSG:4326')


def calculate_all_isochrones(G, center_point, times, speed_kmh, mode):
    """计算所有时间阈值的等时圈"""
    isochrones = []

    for t in sorted(times, reverse=True):
        print(f"  计算 {t} 分钟等时圈...")
        iso = calculate_isochrone(G, center_point, t, speed_kmh)
        if iso is not None:
            iso['time_minutes'] = t
            iso['mode'] = mode
            isochrones.append(iso)

    if isochrones:
        all_iso = gpd.GeoDataFrame(
            data={'time_minutes': [i['time_minutes'].iloc[0] for i in isochrones],
                  'mode': mode},
            geometry=[i.geometry.iloc[0] for i in isochrones],
            crs='EPSG:4326'
        )
        return all_iso
    return None


def plot_isochrones(G, isochrones_gdf, center_point, speed, mode, save_path):
    """绘制等时圈"""
    fig, ax = plt.subplots(figsize=(12, 10))

    # 绘制路网
    ox.plot_graph(G, ax=ax, node_size=0, edge_color='lightgray',
                  edge_linewidth=0.5, show=False, close=False)

    # 颜色渐变
    n = len(isochrones_gdf)
    colors = plt.cm.viridis(np.linspace(0.2, 0.8, n))

    # 绘制等时圈（从大到小）
    for i, (idx, row) in enumerate(isochrones_gdf.iterrows()):
        poly = row.geometry
        t = row['time_minutes']
        color = colors[n - 1 - i]

        gpd.GeoSeries([poly]).plot(ax=ax, facecolor=color, edgecolor='black',
                                   linewidth=2, alpha=0.6)

        centroid = poly.centroid
        ax.annotate(f'{t}min', (centroid.x, centroid.y), fontsize=10,
                    ha='center', color='white', weight='bold')

    # 标记起点
    ax.plot(center_point[1], center_point[0], 'r*', markersize=20, label='莲花国际广场')
    ax.legend(loc='upper right')
    ax.set_title(f'{mode}等时圈 (速度: {speed} km/h)', fontsize=14)

    plt.tight_layout()
    plt.savefig(save_path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"  已保存: {save_path}")


def main():
    print("=" * 60)
    print("计算莲花国际广场等时圈")
    print("=" * 60)

    # 加载路网
    print("\n加载路网数据...")
    with open('road_networks/莲花国际广场_walk_20260514_152027.pkl', 'rb') as f:
        G_walk = pickle.load(f)
    with open('road_networks/莲花国际广场_drive_20260514_152035.pkl', 'rb') as f:
        G_drive = pickle.load(f)

    print(f"步行路网: {len(G_walk.nodes)} 节点, {len(G_walk.edges)} 边")
    print(f"驾车路网: {len(G_drive.nodes)} 节点, {len(G_drive.edges)} 边")

    # 步行等时圈
    print("\n计算步行等时圈...")
    iso_walk = calculate_all_isochrones(G_walk, CENTER_POINT, ISOCHRONE_TIMES,
                                         TRAVEL_SPEEDS['walk'], '步行')
    if iso_walk is not None and not iso_walk.empty:
        plot_isochrones(G_walk, iso_walk, CENTER_POINT, TRAVEL_SPEEDS['walk'],
                        '步行', '莲花国际广场_步行等时圈.png')
        iso_walk.to_file('莲花国际广场_步行等时圈.geojson', driver='GeoJSON')
        print(f"  已保存: 莲花国际广场_步行等时圈.geojson")

    # 骑车等时圈（使用步行路网）
    print("\n计算骑车等时圈...")
    iso_bike = calculate_all_isochrones(G_walk, CENTER_POINT, ISOCHRONE_TIMES,
                                        TRAVEL_SPEEDS['bike'], '骑车')
    if iso_bike is not None and not iso_bike.empty:
        plot_isochrones(G_walk, iso_bike, CENTER_POINT, TRAVEL_SPEEDS['bike'],
                        '骑车', '莲花国际广场_骑车等时圈.png')
        iso_bike.to_file('莲花国际广场_骑车等时圈.geojson', driver='GeoJSON')
        print(f"  已保存: 莲花国际广场_骑车等时圈.geojson")

    # 驾车等时圈
    print("\n计算驾车等时圈...")
    iso_drive = calculate_all_isochrones(G_drive, CENTER_POINT, ISOCHRONE_TIMES,
                                         TRAVEL_SPEEDS['drive'], '驾车')
    if iso_drive is not None and not iso_drive.empty:
        plot_isochrones(G_drive, iso_drive, CENTER_POINT, TRAVEL_SPEEDS['drive'],
                        '驾车', '莲花国际广场_驾车等时圈.png')
        iso_drive.to_file('莲花国际广场_驾车等时圈.geojson', driver='GeoJSON')
        print(f"  已保存: 莲花国际广场_驾车等时圈.geojson")

    # 统计面积
    print("\n" + "=" * 60)
    print("等时圈面积统计")
    print("=" * 60)

    def calc_area(gdf):
        gdf_proj = gdf.to_crs('EPSG:3857')
        return gdf_proj.geometry.area / 1e6

    print("\n步行等时圈:")
    if iso_walk is not None and not iso_walk.empty:
        for idx, row in iso_walk.iterrows():
            area = calc_area(gpd.GeoDataFrame(geometry=[row.geometry], crs='EPSG:4326'))[0]
            print(f"  {row['time_minutes']}分钟: {area:.2f} 平方公里")

    print("\n骑车等时圈:")
    if iso_bike is not None and not iso_bike.empty:
        for idx, row in iso_bike.iterrows():
            area = calc_area(gpd.GeoDataFrame(geometry=[row.geometry], crs='EPSG:4326'))[0]
            print(f"  {row['time_minutes']}分钟: {area:.2f} 平方公里")

    print("\n驾车等时圈:")
    if iso_drive is not None and not iso_drive.empty:
        for idx, row in iso_drive.iterrows():
            area = calc_area(gpd.GeoDataFrame(geometry=[row.geometry], crs='EPSG:4326'))[0]
            print(f"  {row['time_minutes']}分钟: {area:.2f} 平方公里")

    print("\n完成！")


if __name__ == "__main__":
    main()